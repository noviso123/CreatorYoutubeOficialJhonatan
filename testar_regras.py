#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificações locais sem dependências externas para as regras críticas do Creator Youtube.

Este primeiro conjunto cobre as correções de duração, roteiro manual, thumbnail e cadastro
preservado de canais. Ele deve ser ampliado para os demais Itens 1–22 e executado em PowerShell
nativo antes de considerar a implementação validada.
"""
from __future__ import annotations

import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def cli_default(relative: str, option: str):
    tree = ast.parse(read_text(relative), filename=relative)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr != "add_argument" or not node.args:
            continue
        try:
            options = [ast.literal_eval(arg) for arg in node.args if isinstance(arg, ast.Constant)]
        except (ValueError, TypeError):
            continue
        if option in options:
            for keyword in node.keywords:
                if keyword.arg == "default":
                    return ast.literal_eval(keyword.value)
    raise AssertionError(f"Opção CLI não encontrada: {relative} {option}")


class TestRegrasCriticas(unittest.TestCase):
    def test_cinco_canais_atuais_preservados(self):
        data = json.loads(read_text("content/canais.json"))
        canais = data["canais"]
        self.assertEqual(
            set(canais),
            {
                "jhonatansatiro1",
                "jhonatan-diaadia",
                "spot-the-glitch",
                "constelacao-sistemica-terapia",
                "drama-shorts-play",
            },
        )
        self.assertIn(data["canal_ativo"], canais)

    def test_intervalos_padrao_de_shorts_e_series(self):
        # Decisão C2: o CLI não fixa mais 75–120 s; sem --min/--max vale a
        # faixa do formato do canal. Defaults None = "derivar por canal".
        path = "robots/shorts_maker.py"
        self.assertIsNone(cli_default(path, "--min-duration"))
        self.assertIsNone(cli_default(path, "--max-duration"))
        self.assertIsNone(cli_default(path, "--min-duration-serie"))
        self.assertIsNone(cli_default(path, "--max-duration-serie"))
        from robots.shorts_regras import FAIXAS_DURACAO_FORMATO, formato_para_canal
        self.assertEqual(FAIXAS_DURACAO_FORMATO["narracao"], (47.0, 62.0))
        self.assertEqual(FAIXAS_DURACAO_FORMATO["drama"], (48.0, 62.0))
        self.assertEqual(FAIXAS_DURACAO_FORMATO["misterio"], (60.0, 120.0))
        self.assertEqual(FAIXAS_DURACAO_FORMATO["vlog"], (60.0, 120.0))
        self.assertEqual(formato_para_canal("drama-shorts-play"), "drama")
        self.assertEqual(formato_para_canal("jhonatansatiro1"), "misterio")
        self.assertEqual(formato_para_canal("spot-the-glitch"), "glitch")

    def test_short_falha_fora_da_duracao_sem_alterar_texto_manual(self):
        source = read_text("robots/shorts_maker.py")
        self.assertIn("if dur > max_dur:", source)
        self.assertIn("if dur < min_dur:", source)
        self.assertIn("if texto_custom:", source)
        self.assertIn("não será cortado nem acelerado automaticamente", source)

    def test_intervalo_e_bloqueios_de_video_longo(self):
        source = read_text("robots/free_engine.py")
        tree = ast.parse(source, filename="robots/free_engine.py")
        constants = {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign)
            and node.targets
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in {"LONGO_MIN_SEG", "LONGO_MAX_SEG"}
        }
        self.assertEqual(constants.get("LONGO_MIN_SEG"), 1860.0)
        self.assertEqual(constants.get("LONGO_MAX_SEG"), 2760.0)
        self.assertIn("dur_final < LONGO_MIN_SEG or dur_final > LONGO_MAX_SEG", source)
        self.assertIn("if total_real > teto_real and roteiro_manual:", source)

    def test_thumbnail_nos_tres_primeiros_frames_no_render_longo(self):
        source = read_text("robots/free_engine.py")
        self.assertIn("overlay=0:0:enable='lt(n,3)'", source)
        self.assertIn("injetar_thumbnail_nos_3_primeiros_frames(output_mp4", source)

    def test_agendadores_usam_duracoes_compativeis(self):
        short_scheduler = read_text("robots/agendador_grade_completa.py")
        # O agendador NÃO pode mais forçar 75/120: a faixa é derivada por
        # formato do canal dentro do shorts_maker (decisão C2).
        self.assertNotIn('"--min-duration", "75"', short_scheduler)
        self.assertNotIn('"--max-duration", "120"', short_scheduler)
        long_scheduler = read_text("robots/agendador_longos_grade.py")
        self.assertIn("max_minutos: int = 46", long_scheduler)
        self.assertIn("default=46", long_scheduler)

    def test_json_de_agentes_tem_sintaxe_valida(self):
        json.loads(read_text("content/agentes-por-canal.json"))

    def test_sintaxe_python_dos_modulos_alterados(self):
        paths = (
            "robots/free_engine.py",
            "robots/shorts_maker.py",
            "robots/shorts_regras.py",
            "robots/roteiro.py",
            "robots/roteiro_nicho.py",
            "robots/animacao_2d.py",
            "robots/materiais.py",
            "robots/diretor_visual.py",
            "robots/avatar_falante.py",
            # REMOVIDO em 2026-12-06: robots/avaliador_shorts.py (apagado).
            "robots/validador_pre_render.py",
            "robots/novela_regras_3d.py",
            "robots/insert_3d.py",
            "robots/gerar_episodio_piloto_threejs.py",
            "robots/aprendizado_roteiro.py",
            "robots/studio_layouts.py",
            "robots/agendador_grade_completa.py",
            "robots/agendador_longos_grade.py",
            "robots/gerar_video.py",
            "testar_regras.py",
        )
        for relative in paths:
            with self.subTest(path=relative):
                ast.parse(read_text(relative), filename=relative)

    # ---- Reconstrução viral (2026-12-06) ----
    def test_gancho_nunca_cortado_no_meio_da_frase(self):
        from robots.shorts_regras import gancho_frase_completa
        gancho = gancho_frase_completa(
            "Imagine que você descobre um segredo que muda tudo na sua vida para sempre", max_palavras=9
        )
        self.assertLessEqual(len(gancho.split()), 9)
        self.assertNotRegex(gancho, r"\b(da|do|de|na|no|em|para|com|por|que|não|nao)\s*$")
        # Frase completa: termina em palavra de conteúdo, não em stopword.
        self.assertTrue(gancho.rstrip(".!?,;:").split()[-1].lower() not in {"da", "do", "de", "na", "no", "em"})

    def test_titulo_escrito_para_video_limite_50(self):
        from robots.shorts_regras import titulo_escrito_para_video
        titulo = titulo_escrito_para_video(
            "Mininovelas em episódios curtos de até 60 segundos com reviravoltas dramáticas",
        )
        self.assertLessEqual(len(titulo), 50)
        self.assertNotRegex(titulo, r"\b(da|do|de|na|no|em|para|com|por|que)\s*$")

    def test_enigma_maximo_5_segundos(self):
        from robots.shorts_regras import ENIGMA_MAX_S
        self.assertEqual(ENIGMA_MAX_S, 5.0)

    def test_spot_sem_portugues_levanta_erro(self):
        from robots.shorts_regras import verificar_sem_portugues
        blocos_pt = [{"texto": "Você precisa ouvir isso agora mesmo."}]
        with self.assertRaises(ValueError):
            verificar_sem_portugues(blocos_pt, "en-US")
        # Português passa direto no canal pt-BR.
        verificar_sem_portugues(blocos_pt, "pt-BR")
        blocos_en = [{"texto": "You need to hear this right now."}]
        verificar_sem_portugues(blocos_en, "en-US")

    def test_estruturas_por_nicho(self):
        from robots.roteiro_nicho import (
            METAS_POR_NICHO, modo_legenda_para_formato, regras_nicho, ritmo_para_formato,
        )
        self.assertEqual(modo_legenda_para_formato("drama"), "nenhuma")
        self.assertEqual(modo_legenda_para_formato("misterio"), "nenhuma")
        self.assertEqual(modo_legenda_para_formato("vlog"), "pequena")
        self.assertEqual(modo_legenda_para_formato("glitch"), "gigante")
        self.assertEqual(ritmo_para_formato("drama"), "drama")
        self.assertEqual(ritmo_para_formato("misterio"), "dinamico")
        self.assertTrue(len(regras_nicho("drama")) >= 3)
        self.assertTrue(len(regras_nicho("misterio")) >= 3)
        self.assertIn("drama", METAS_POR_NICHO)
        self.assertIn("misterio", METAS_POR_NICHO)
        self.assertGreaterEqual(METAS_POR_NICHO["misterio"]["like_view_min_pct"], 3.0)

    def test_tema_historia_drama(self):
        from robots.roteiro_nicho import tema_historia_drama
        historia = tema_historia_drama("Mininovelas em episódios curtos de até 60 segundos")
        self.assertNotIn("episódios curtos", historia)
        self.assertTrue(len(historia) > 20)
        real = tema_historia_drama("O gerente humilha a faxineira sem saber que ela é a dona do prédio")
        self.assertIn("faxineira", real)

    def test_validador_sinaliza_card_unico(self):
        # O check 11 (variedade visual mínima) continua como DIAGNÓSTICO:
        # sinaliza card único, mas não bloqueia mais o render.
        from robots.validador_pre_render import _checks_playbook_minimos
        blocos = [
            {"texto": "Imagine que você encontra um documento secreto no escritório."},
            {"texto": "O documento revela um desvio de cinquenta milhões da holding."},
            {"texto": "Você confronta o gerente com as provas na reunião."},
            {"texto": "Ele nega tudo, mas a câmera gravou cada palavra dita."},
        ]
        midias_1 = {"titulo_viral": "O DOCUMENTO secreto que derrubou o gerente", "fotos": [{"arquivo": "/tmp/foto1.jpg"}]}
        _e, _a, _c, checks = _checks_playbook_minimos("documento secreto", blocos, midias_1, False, None)
        check11 = next(c for c in checks if c["check"] == 11)
        self.assertEqual(check11["status"], "erro")
        midias_8 = {"titulo_viral": "O DOCUMENTO secreto que derrubou o gerente",
                    "fotos": [{"arquivo": f"/tmp/foto{i}.jpg"} for i in range(8)]}
        _e2, _a2, _c2, checks2 = _checks_playbook_minimos("documento secreto", blocos, midias_8, False, None)
        check11b = next(c for c in checks2 if c["check"] == 11)
        self.assertEqual(check11b["status"], "ok")

    def test_fundos_procedurais_distintos(self):
        import hashlib
        import tempfile
        from robots.materiais import gerar_fundos_procedurais
        with tempfile.TemporaryDirectory() as tmp:
            fundos = gerar_fundos_procedurais(tmp, 4, "documento secreto", "jhonatansatiro1", 42)
            self.assertEqual(len(fundos), 4)
            hashes = {hashlib.md5(Path(f["arquivo"]).read_bytes()).hexdigest() for f in fundos}
            self.assertEqual(len(hashes), 4, "fundos procedurais devem ser visualmente distintos")
            self.assertTrue(all(f.get("origem") == "procedural" for f in fundos))

    def test_avatar_estatico_por_padrao(self):
        import inspect
        from robots.avatar_falante import gerar_avatar, gerar_avatar_estatico
        self.assertFalse(inspect.signature(gerar_avatar).parameters["warp"].default)
        maker = read_text("robots/shorts_maker.py")
        self.assertIn("VIDEO_MAKER_AVATAR_WARP", maker)

    def test_sem_bloqueio_por_avaliacao(self):
        # REMOVIDO em 2026-12-06 por ordem do usuário: o sistema de avaliação
        # (nota, gate, trava de material) não pode mais travar o pipeline.
        maker = read_text("robots/shorts_maker.py")
        self.assertNotIn("sys.exit(6)", maker)  # trava de material removida
        self.assertNotIn("sys.exit(7)", maker)  # trava do quality gate removida
        self.assertNotIn("avaliador_shorts", maker)
        self.assertNotIn("nota_minima", maker)
        self.assertNotIn("sem_auto_melhorar", maker)
        self.assertNotIn("avaliacao_qualidade", maker)
        self.assertIn("AVISO DE MATERIAL", maker)  # falta de material vira só log
        # O validador pré-render não devolve mais nota nem "aprovado".
        validador = read_text("robots/validador_pre_render.py")
        self.assertNotIn("nota_prevista", validador)
        self.assertNotIn('"aprovado"', validador)
        self.assertNotIn("sys.exit(4)", maker)

    def test_saida_por_canal(self):
        maker = read_text("robots/shorts_maker.py")
        self.assertIn('output-{canal_ativo_id}.mp4', maker)
        self.assertNotIn('CONTENT_DIR / "output.mp4"', maker)

    def test_regra_6_drama_planos_longos(self):
        from robots.novela_regras_3d import REGRAS_ESTILO_3D
        r6 = REGRAS_ESTILO_3D["regra_6_camera_inquieta"]
        self.assertIn("20", str(r6.get("regime_drama", "")))
        self.assertIn("30", str(r6.get("regime_drama", "")))
        self.assertIn("push-in", str(r6.get("regime_drama", "")).lower())

    def test_insert_3d_limites(self):
        from robots.insert_3d import custo_estimado_min, gerar_insert_3d
        self.assertAlmostEqual(custo_estimado_min(5.0), 5.0 * 24 * 7.1 / 60.0, places=1)
        with self.assertRaises(ValueError):
            gerar_insert_3d("Teste de insert curto.", "/tmp/insert_teste.mp4", duracao_s=10.0)

    def test_metas_por_nicho_no_aprendizado(self):
        data = json.loads(read_text("content/aprendizado-canais.json"))
        for canal_id, info in data["canais"].items():
            with self.subTest(canal=canal_id):
                self.assertIn("metas_nicho", info)
                self.assertIn("like_view_min_pct", info["metas_nicho"])

    def test_rate_efetivo_e_curva_kokoro(self):
        import os
        from robots.shorts_regras import (
            _fator_duracao_kokoro, _rate_efetivo, _velocidade_para_ppm_alvo,
        )
        os.environ["VIDEO_MAKER_RATE"] = "+5%"
        # O rate explícito vence o env (o bug do piloto: o retry não mudava nada).
        self.assertEqual(_rate_efetivo("-20%"), "-20%")
        self.assertEqual(_rate_efetivo("+8%"), "+8%")
        self.assertEqual(_rate_efetivo(None), "+5%")
        # Curva medida: 1.05 -> fator 1.0; -40% (0.6) -> x1,452.
        self.assertAlmostEqual(_fator_duracao_kokoro(1.05), 1.0, places=2)
        self.assertAlmostEqual(_fator_duracao_kokoro(0.60), 1.452, places=2)
        # 184 ppm a +5% precisa de ~0,73 de velocidade (rate ~-27%), não -15%.
        vel = _velocidade_para_ppm_alvo(184.0, 1.05)
        self.assertGreater(vel, 0.65)
        self.assertLess(vel, 0.80)

    def test_plano_animado_todos_os_canais(self):
        import json as _json
        from robots.animacao_2d import (
            CAMERA_POR_FORMATO, ELENCO_POR_CANAL, planejar_cenas_animadas,
            validar_plano,
        )
        from robots.shorts_regras import formato_para_canal
        blocos = [
            {"texto": "Imagine o gerente humilhando a faxineira diante de todos."},
            {"texto": "Ele derruba o balde dela e grita que faxineira não entra na reunião."},
            {"texto": "Ela recolhe tudo em silêncio enquanto todos filmam pelo celular."},
            {"texto": "No dia seguinte ele é chamado à sala da presidência."},
            {"texto": "É ela, de terno, com a escritura do prédio nas mãos."},
            {"texto": "A faxineira é a dona do prédio. Comenta PARTE 2."},
        ]
        tempos = [{"start": i * 8.0, "end": (i + 1) * 8.0} for i in range(len(blocos))]
        for canal_id in ELENCO_POR_CANAL:
            with self.subTest(canal=canal_id):
                fmt = formato_para_canal(canal_id)
                plano = planejar_cenas_animadas(blocos, tempos, fmt, canal_id, "teste")
                self.assertEqual(validar_plano(plano), [])
                self.assertGreaterEqual(plano["n_cenas"], len(blocos))
                # Motor implementado (FASE 1, 06/12/2026): o plano agora usa o
                # caminho animado; o estado "motor ausente / legado" era o
                # comportamento anterior à existência do motor.
                self.assertTrue(plano["motor_disponivel"])
                self.assertEqual(plano["caminho_visual"], "animacao_2d")
                self.assertEqual(plano["elenco_status"], "desenho_chibi_v1")
                self.assertTrue(plano["elenco"])
                self.assertTrue(any("interacao" in c for c in plano["cenas"]))
                _json.dumps(plano, ensure_ascii=False)
                plano2 = planejar_cenas_animadas(blocos, tempos, fmt, canal_id, "teste")
                self.assertEqual(plano, plano2, "plano deve ser determinístico")
        # Regimes de câmera por formato (decisão C1).
        self.assertEqual(CAMERA_POR_FORMATO["drama"]["tipo"], "push_in_lento")
        self.assertEqual(CAMERA_POR_FORMATO["drama"]["duracao_plano_s"], 25.0)
        self.assertEqual(CAMERA_POR_FORMATO["glitch"]["duracao_plano_s"], 1.6)
        self.assertEqual(CAMERA_POR_FORMATO["vlog"]["tipo"], "estatica_tripe")

    def test_motor_animacao_interface(self):
        from robots.animacao_2d import (
            motor_disponivel, renderizar_cena_animada, renderizar_short_animado,
        )
        # Motor implementado (FASE 1, 06/12/2026): disponível e renderizando.
        self.assertTrue(motor_disponivel())
        cena = {"indice": 0, "bloco_idx": 0, "subcena": 0,
                "texto": "Imagine o gerente humilhando a faxineira diante de todos.",
                "inicio_s": 0.0, "fim_s": 1.0, "duracao_s": 1.0,
                "cenario": "escritorio_corporativo",
                "personagens": [{"id": "antagonista", "papel": "antagonista",
                                 "posicao": [300, 1100], "escala": 1.0,
                                 "expressao": "raiva", "acao": "apontar",
                                 "em_destaque": True}],
                "camera": {"tipo": "push_in_lento", "duracao_plano_s": 25.0, "cortes_por_min": 2.5},
                "transicao": "deslize_suave", "legenda_modo": "nenhuma",
                "marcacao_visual": None, "palavras": []}
        saida = renderizar_cena_animada(cena, "/tmp/teste_motor_cena")
        self.assertTrue(saida.exists() and saida.stat().st_size > 10_000)
        # Plano vazio continua sendo erro — mas de validação, não de ausência do motor.
        with self.assertRaises(ValueError):
            renderizar_short_animado({}, "/tmp/a.mp3", "/tmp/l.srt", "/tmp/s.mp4")

    def test_validador_check_15_interatividade(self):
        from robots.validador_pre_render import _checks_playbook_minimos
        blocos = [
            {"texto": "Imagine que você encontra um documento secreto no escritório."},
            {"texto": "O documento revela um desvio de cinquenta milhões da holding."},
            {"texto": "Você confronta o gerente com as provas na reunião."},
            {"texto": "A faxineira é a dona do prédio. Comenta PARTE 2."},
        ]
        midias = {"titulo_viral": "O DOCUMENTO secreto que derrubou o gerente",
                  "formato": "drama",
                  "fotos": [{"arquivo": f"/tmp/foto{i}.jpg"} for i in range(8)]}
        _e, _a, _c, checks = _checks_playbook_minimos("documento secreto", blocos, midias, False, None)
        check15 = next(c for c in checks if c["check"] == 15)
        self.assertEqual(check15["status"], "ok")
        blocos_sem = [dict(b) for b in blocos]
        blocos_sem[-1] = {"texto": "A faxineira é a dona do prédio e todos aplaudem."}
        _e2, _a2, _c2, checks2 = _checks_playbook_minimos("documento secreto", blocos_sem, midias, False, None)
        check15b = next(c for c in checks2 if c["check"] == 15)
        self.assertEqual(check15b["status"], "aviso")

    def test_mov_text_embutido_no_mp4(self):
        import shutil
        import subprocess
        import tempfile
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            self.skipTest("ffmpeg indisponível")
        from robots.shorts_regras import embutir_legenda_mov_text
        with tempfile.TemporaryDirectory() as tmp:
            mp4 = Path(tmp) / "curto.mp4"
            subprocess.run([ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:d=2",
                            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "2",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                            "-shortest", str(mp4)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            srt = Path(tmp) / "leg.srt"
            srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nTeste de legenda\n", encoding="utf-8")
            ok = embutir_legenda_mov_text(str(mp4), srt, ffmpeg, "pt-BR")
            self.assertTrue(ok)
            probe = subprocess.run([ffmpeg, "-i", str(mp4)], capture_output=True, text=True)
            self.assertIn("mov_text", probe.stderr)


    def test_regras_estilo_e_motor_novela_3d(self):
        from robots.novela_regras_3d import MotorNovelaVisual3D, REGRAS_ESTILO_3D, EXPRESSOES_FACIAIS_CANONICAS
        from robots.roteiro_viral import gerar_roteiro_novela_3d
        from robots.orquestrador_agentes import OrquestradorAgentes

        self.assertGreaterEqual(len(EXPRESSOES_FACIAIS_CANONICAS), 40)
        self.assertIn("regra_1_forma", REGRAS_ESTILO_3D)
        self.assertIn("regra_5_movimento_antecipado", REGRAS_ESTILO_3D)
        self.assertIn("regra_6_camera_inquieta", REGRAS_ESTILO_3D)

        # Validar roteirização de novela
        rot = gerar_roteiro_novela_3d("O Golpe do Banco", canal_id="drama-shorts-play", duracao_s=85.0)
        self.assertEqual(rot["tipo"], "novela_episodica_3d")
        self.assertTrue(rot["validacao_regras"]["regra_2_segunda_pessoa"])
        self.assertGreaterEqual(len(rot["storyboard"]), 5)

        # Validar gatilhos de palavra com antecipação (5-6 frames)
        motor = MotorNovelaVisual3D()
        palavras_mock = [
            {"word": "Imagine", "start": 0.0, "end": 0.4},
            {"word": "você", "start": 0.5, "end": 0.8},
            {"word": "dinheiro", "start": 1.2, "end": 1.6},
            {"word": "cofre", "start": 2.0, "end": 2.5}
        ]
        gatilhos = motor.gerar_mapa_gatilhos_audio(palavras_mock)
        self.assertEqual(len(gatilhos), 4)
        gatilho_dinheiro = next(g for g in gatilhos if g.palavra == "dinheiro")
        self.assertEqual(gatilho_dinheiro.expressao, "triunfo")
        self.assertEqual(gatilho_dinheiro.antecipacao_ms, 160)

        # Validar plano no orquestrador
        orc = OrquestradorAgentes("drama-shorts-play")
        plano = orc.preparar_plano_producao("O Golpe do Banco", tipo="novela")
        self.assertIn("motor_3d_novela", plano)
        self.assertEqual(len(plano["motor_3d_novela"]["subagentes_especializados"]), 6)

        # Validar Poses, Respiração Contínua, Big Face e 5 Checagens
        from robots.novela_regras_3d import (
            POSES_ESQUELETICAS_CANONICAS,
            calcular_respiracao_continua,
            aplicar_enquadramento_big_face,
            otimizar_pausas_audio,
            configurar_sonoplastia_ducking,
            executar_5_checagens_revisao_automatica
        )
        self.assertIn("apontando_acusatorio", POSES_ESQUELETICAS_CANONICAS)
        self.assertIn("maos_na_cabeca_choque", POSES_ESQUELETICAS_CANONICAS)

        # Respiração sutil maior que zero
        resp = calcular_respiracao_continua(1.0)
        self.assertIn("peito_expansao", resp)

        # Big Face ativado em reviravolta
        bf = aplicar_enquadramento_big_face(reviravolta=True)
        self.assertTrue(bf["ativo"])
        self.assertEqual(bf["tipo_enquadramento"], "big_face_dramatico")
        self.assertEqual(bf["zoom_scale"], 2.4)

        # Otimização de áudio sem silêncio
        mock_audio = [
            {"word": "O", "start": 0.0, "end": 0.2},
            {"word": "segredo", "start": 1.2, "end": 1.6}  # 1.0s de silêncio morto
        ]
        otim = otimizar_pausas_audio(mock_audio, limite_pausa_s=0.2)
        self.assertGreater(otim["economia_s"], 0.5)

        # Sonoplastia e 5 Checagens
        sono = configurar_sonoplastia_ducking()
        self.assertEqual(sono["padrao_youtube_lufs"], -14.0)
        self.assertTrue(sono["trilha_ducking_ativo"])

        rev = executar_5_checagens_revisao_automatica(rot["storyboard"], mock_audio)
        self.assertEqual(rev["status"], "aprovado")
        self.assertEqual(rev["total_testes_passados"], 5)

        # Validar Catálogo de Maquetes Modulares e Antítese Provocativa
        from robots.novela_regras_3d import (
            CENARIOS_MAQUETE_MODULARES,
            obter_maquete_cenario,
            gerar_gancho_antitese_dramatica
        )
        self.assertIn("sala_mansao_confronto", CENARIOS_MAQUETE_MODULARES)
        self.assertIn("escritorio_executivo_testamento", CENARIOS_MAQUETE_MODULARES)
        self.assertIn("galpao_abandonado_segredo", CENARIOS_MAQUETE_MODULARES)

        maq = obter_maquete_cenario("sala_mansao_confronto")
        self.assertIn("objetos_base", maq)
        self.assertIn("iluminacao", maq)

        gancho_ant = gerar_gancho_antitese_dramatica("o testamento secreto")
        self.assertTrue(any(term in gancho_ant.lower() for term in ["para", "primeiro", "antes"]))


        # Validar Motor Gerar Tudo em 1-Clique e Aceleração de Hardware
        from robots.hardware_acelerador import detectar_perfil_hardware, obter_parametros_ffmpeg_otimizados
        from robots.gerar_tudo_1_clique import executar_gerar_tudo_1_clique

        hw = detectar_perfil_hardware()
        self.assertGreaterEqual(hw["cpu_threads"], 4)
        self.assertIn("encoder_video", hw)

        ff_args = obter_parametros_ffmpeg_otimizados()
        self.assertIn("-c:v", ff_args)

        pacote = executar_gerar_tudo_1_clique("O Testamento do Milionário", canal_id="drama-shorts-play", duracao_alvo_s=85.0)
        self.assertEqual(pacote["status"], "sucesso_total")
        self.assertEqual(pacote["checagens_revisao"]["status"], "aprovado")

        # Validar Mega Catálogo Audiovisual (50+ SFX, 50+ Ambientes, 50+ VFX, 50+ Músicas)
        from robots.mega_catalogo_audiovisual import (
            CATALOGO_SFX_55,
            CATALOGO_AMBIENTES_52,
            CATALOGO_VFX_52,
            CATALOGO_TRILHAS_52,
            gerar_onda_sfx_procedural,
            gerar_trilha_monetizavel_procedural
        )
        self.assertGreaterEqual(len(CATALOGO_SFX_55), 50)
        self.assertGreaterEqual(len(CATALOGO_AMBIENTES_52), 50)
        self.assertGreaterEqual(len(CATALOGO_VFX_52), 50)
        self.assertGreaterEqual(len(CATALOGO_TRILHAS_52), 50)

        # Testar síntese matemática do SFX
        onda, _ = gerar_onda_sfx_procedural("impacto_revelacao")
        self.assertGreater(len(onda), 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
