import base64
import importlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "guia_transporte"))

import app


def evento(corpo=None, base64_ativo=False):
    texto = corpo if isinstance(corpo, str) or corpo is None else json.dumps(corpo)
    if base64_ativo and texto is not None:
        texto = base64.b64encode(texto.encode("utf-8")).decode("ascii")
    return {
        "httpMethod": "POST",
        "path": "/guias",
        "headers": {"Content-Type": "application/json"},
        "body": texto,
        "isBase64Encoded": base64_ativo,
    }


def corpo_da(resposta):
    return json.loads(resposta["body"])


class GuiaDeTransporteTest(unittest.TestCase):
    def setUp(self):
        importlib.reload(app)

    def test_gera_guia_com_todos_os_campos(self):
        r = app.lambda_handler(
            evento({"requisicaoId": "R-001", "hospital": "H-Recife", "bolsas": ["O-NEG-0142", "O-NEG-0150"]}),
            None,
        )
        guia = corpo_da(r)
        self.assertEqual(r["statusCode"], 201)
        self.assertEqual(guia["guia"], "G-R-001")
        self.assertEqual(guia["requisicaoId"], "R-001")
        self.assertEqual(guia["hospital"], "H-Recife")
        self.assertEqual(guia["bolsas"], ["O-NEG-0142", "O-NEG-0150"])
        self.assertEqual(guia["totalBolsas"], 2)
        self.assertIn("geradaEm", guia)

    def test_resposta_declara_json(self):
        r = app.lambda_handler(evento({"requisicaoId": "R-001"}), None)
        self.assertEqual(r["headers"]["Content-Type"], "application/json")

    def test_hospital_e_bolsas_sao_opcionais(self):
        guia = corpo_da(app.lambda_handler(evento({"requisicaoId": "R-002"}), None))
        self.assertIsNone(guia["hospital"])
        self.assertEqual(guia["bolsas"], [])
        self.assertEqual(guia["totalBolsas"], 0)

    def test_sem_requisicao_id_devolve_400(self):
        r = app.lambda_handler(evento({"hospital": "H-Recife"}), None)
        self.assertEqual(r["statusCode"], 400)
        self.assertEqual(corpo_da(r)["erro"], "requisicaoId obrigatório")

    def test_requisicao_id_vazio_ou_nao_texto_devolve_400(self):
        for valor in ["", "   ", 7, None, ["R-1"]]:
            with self.subTest(valor=valor):
                r = app.lambda_handler(evento({"requisicaoId": valor}), None)
                self.assertEqual(r["statusCode"], 400)

    def test_corpo_ausente_devolve_400(self):
        for corpo in [None, ""]:
            with self.subTest(corpo=corpo):
                r = app.lambda_handler(evento(corpo), None)
                self.assertEqual(r["statusCode"], 400)
                self.assertEqual(corpo_da(r)["erro"], "requisicaoId obrigatório")

    def test_evento_sem_chave_body_devolve_400(self):
        r = app.lambda_handler({}, None)
        self.assertEqual(r["statusCode"], 400)

    def test_json_malformado_devolve_400(self):
        r = app.lambda_handler(evento("{requisicaoId: R-1"), None)
        self.assertEqual(r["statusCode"], 400)
        self.assertIn("inválido", corpo_da(r)["erro"])

    def test_json_que_nao_e_objeto_devolve_400(self):
        for corpo in ["[1, 2]", '"texto"', "42", "null"]:
            with self.subTest(corpo=corpo):
                r = app.lambda_handler(evento(corpo), None)
                self.assertEqual(r["statusCode"], 400)

    def test_bolsas_precisa_ser_lista_de_textos(self):
        for bolsas in ["O-NEG-0142", [1, 2], {"a": 1}, ["ok", 3]]:
            with self.subTest(bolsas=bolsas):
                r = app.lambda_handler(evento({"requisicaoId": "R-1", "bolsas": bolsas}), None)
                self.assertEqual(r["statusCode"], 400)
                self.assertIn("bolsas", corpo_da(r)["erro"])

    def test_corpo_em_base64_e_decodificado(self):
        r = app.lambda_handler(evento({"requisicaoId": "R-9", "hospital": "H-Olinda"}, base64_ativo=True), None)
        self.assertEqual(r["statusCode"], 201)
        self.assertEqual(corpo_da(r)["hospital"], "H-Olinda")

    def test_base64_invalido_devolve_400(self):
        e = evento("isto não é base64 válido!!!")
        e["isBase64Encoded"] = True
        self.assertEqual(app.lambda_handler(e, None)["statusCode"], 400)

    def test_acentos_nao_sao_escapados(self):
        r = app.lambda_handler(evento({"requisicaoId": "R-1", "hospital": "Hospital da Restauração"}), None)
        self.assertIn("Restauração", r["body"])

    def test_contador_cresce_no_mesmo_ambiente(self):
        contagens = [
            corpo_da(app.lambda_handler(evento({"requisicaoId": f"R-{i}"}), None))["invocacaoNesteAmbiente"]
            for i in range(3)
        ]
        self.assertEqual(contagens, [1, 2, 3])

    def test_contador_tambem_conta_chamadas_invalidas(self):
        app.lambda_handler(evento({}), None)
        guia = corpo_da(app.lambda_handler(evento({"requisicaoId": "R-1"}), None))
        self.assertEqual(guia["invocacaoNesteAmbiente"], 2)

    def test_ambiente_novo_zera_contador_e_muda_de_id(self):
        primeiro = corpo_da(app.lambda_handler(evento({"requisicaoId": "R-1"}), None))
        app.lambda_handler(evento({"requisicaoId": "R-2"}), None)
        importlib.reload(app)
        novo = corpo_da(app.lambda_handler(evento({"requisicaoId": "R-3"}), None))
        self.assertEqual(primeiro["invocacaoNesteAmbiente"], 1)
        self.assertEqual(novo["invocacaoNesteAmbiente"], 1)
        self.assertNotEqual(primeiro["ambienteId"], novo["ambienteId"])

    def test_mesmo_ambiente_mantem_o_id(self):
        a = corpo_da(app.lambda_handler(evento({"requisicaoId": "R-1"}), None))
        b = corpo_da(app.lambda_handler(evento({"requisicaoId": "R-2"}), None))
        self.assertEqual(a["ambienteId"], b["ambienteId"])

    def test_demorar_dorme_cinco_segundos(self):
        with mock.patch.object(app.time, "sleep") as dormir:
            r = app.lambda_handler(evento({"requisicaoId": "R-3", "demorar": True}), None)
        dormir.assert_called_once_with(5.0)
        self.assertEqual(r["statusCode"], 201)

    def test_sem_demorar_nao_dorme(self):
        with mock.patch.object(app.time, "sleep") as dormir:
            app.lambda_handler(evento({"requisicaoId": "R-3", "demorar": False}), None)
        dormir.assert_not_called()

    def test_pedido_invalido_nao_dorme_mesmo_com_demorar(self):
        with mock.patch.object(app.time, "sleep") as dormir:
            r = app.lambda_handler(evento({"demorar": True}), None)
        dormir.assert_not_called()
        self.assertEqual(r["statusCode"], 400)

    def test_tempo_de_espera_pode_ser_configurado_por_variavel_de_ambiente(self):
        with mock.patch.dict("os.environ", {"SEGUNDOS_DE_ESPERA": "0.01"}):
            importlib.reload(app)
        with mock.patch.object(app.time, "sleep") as dormir:
            app.lambda_handler(evento({"requisicaoId": "R-3", "demorar": True}), None)
        dormir.assert_called_once_with(0.01)


if __name__ == "__main__":
    unittest.main()
