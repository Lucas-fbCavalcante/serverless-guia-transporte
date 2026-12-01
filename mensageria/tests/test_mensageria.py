import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import consumidor
import produtor
import resumo_divisao
from fila_falsa import FilaFalsa, RelogioFalso

URL = "http://fila/guias"


def silenciar(funcao, *args, **kwargs):
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        resultado = funcao(*args, **kwargs)
    return resultado, saida.getvalue()


class ProdutorTest(unittest.TestCase):
    def test_publica_vinte_validos_e_um_invalido(self):
        fila = FilaFalsa(RelogioFalso())
        total = produtor.publicar(fila, URL)
        corpos = [json.loads(m["Body"]) for m in fila.mensagens]
        self.assertEqual(21, total)
        self.assertEqual(21, len(corpos))
        self.assertEqual(20, sum(1 for c in corpos if "requisicaoId" in c))
        self.assertEqual(1, sum(1 for c in corpos if "requisicaoId" not in c))
        self.assertEqual("R-001", corpos[0]["requisicaoId"])
        self.assertEqual("R-020", corpos[19]["requisicaoId"])


class ConsumidorTest(unittest.TestCase):
    def setUp(self):
        self.relogio = RelogioFalso()
        self.fila = FilaFalsa(self.relogio)

    def test_processa_e_apaga_as_mensagens_validas(self):
        produtor.publicar(self.fila, URL)
        processados = set()
        for _ in range(3):
            silenciar(consumidor.consumir_uma_vez, self.fila, URL, processados)
        self.assertEqual(20, len(processados))
        self.assertEqual(1, self.fila.quantidade())

    def test_mensagem_invalida_volta_apos_o_visibility_timeout_com_contador_crescente(self):
        self.fila.send_message(URL, json.dumps({"hospital": "H-Recife"}))
        contadores = []
        for _ in range(3):
            _, saida = silenciar(consumidor.consumir_uma_vez, self.fila, URL, set())
            contadores.append(saida)
            self.relogio.avancar(15)
        self.assertIn("'ApproximateReceiveCount': '1'", contadores[0])
        self.assertIn("'ApproximateReceiveCount': '2'", contadores[1])
        self.assertIn("'ApproximateReceiveCount': '3'", contadores[2])
        self.assertEqual(1, self.fila.quantidade())

    def test_invalida_nao_reaparece_antes_do_visibility_timeout(self):
        self.fila.send_message(URL, json.dumps({"hospital": "H-Recife"}))
        silenciar(consumidor.consumir_uma_vez, self.fila, URL, set())
        self.relogio.avancar(10)
        recebidas, _ = silenciar(consumidor.consumir_uma_vez, self.fila, URL, set())
        self.assertEqual(0, recebidas)

    def test_nao_apaga_a_mensagem_quando_o_processamento_falha(self):
        self.fila.send_message(URL, json.dumps({"requisicaoId": "R-001"}))
        original = consumidor.processar
        consumidor.processar = lambda pedido: (_ for _ in ()).throw(RuntimeError("queda"))
        try:
            silenciar(consumidor.consumir_uma_vez, self.fila, URL, set())
        finally:
            consumidor.processar = original
        self.assertEqual(1, self.fila.quantidade())

    def test_mensagem_duplicada_gera_uma_unica_guia(self):
        pedido = json.dumps({"requisicaoId": "R-007", "hospital": "H-Recife"})
        self.fila.send_message(URL, pedido)
        self.fila.send_message(URL, pedido)
        _, saida = silenciar(consumidor.consumir_uma_vez, self.fila, URL, set())
        self.assertEqual(1, saida.count("guia G-R-007"))
        self.assertIn("duplicada", saida)
        self.assertEqual(0, self.fila.quantidade())

    def test_dois_consumidores_dividem_as_mensagens_sem_repetir(self):
        for i in range(1, 21):
            self.fila.send_message(URL, json.dumps({"requisicaoId": f"R-{i:03d}"}))
        a, b = set(), set()
        while self.fila.quantidade():
            silenciar(consumidor.consumir_uma_vez, self.fila, URL, a)
            silenciar(consumidor.consumir_uma_vez, self.fila, URL, b)
        self.assertEqual(20, len(a) + len(b))
        self.assertEqual(set(), a & b)
        self.assertTrue(a and b)


class ResumoDivisaoTest(unittest.TestCase):
    def escrever(self, pasta, nome, linhas):
        caminho = os.path.join(pasta, nome)
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write("\n".join(linhas) + "\n")
        return caminho

    def test_resume_a_divisao_e_a_ordem(self):
        with tempfile.TemporaryDirectory() as pasta:
            um = self.escrever(pasta, "um.txt", [
                "111 consumidor esperando", "111 guia G-R-001 H-Recife", "111 guia G-R-002 H-Recife",
                "falhou; volta para a fila: mensagem sem requisicaoId"])
            dois = self.escrever(pasta, "dois.txt", [
                "222 guia G-R-004 H-Recife", "222 guia G-R-003 H-Recife"])
            resumo = resumo_divisao.resumir([um, dois])
        self.assertIn("PID 111, 2 guias, ordem crescente dentro do consumidor: sim", resumo)
        self.assertIn("PID 222, 2 guias, ordem crescente dentro do consumidor: nao", resumo)
        self.assertIn("total de guias: 4; distintas: 4; repetidas: 0", resumo)


if __name__ == "__main__":
    unittest.main()
