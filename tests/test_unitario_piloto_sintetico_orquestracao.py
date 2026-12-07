"""
test_unitario_piloto_sintetico_orquestracao.py — Camada 1: orçamento, parada no teto, redação de
segredo e rotações do piloto de positivos sintéticos (ADR-0022), com um gerador FALSO.

Nenhum teste chama modelo nem rede: `gerar_fn` é uma função local que devolve exemplos e uso de
tokens inventados. O ponto crítico é financeiro e de segredo: a execução para ANTES de uma chamada
que passaria do teto, e nenhum valor de chave ou host aparece em arquivo gravado.
"""

import importlib.util
import json
import os

import pytest

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(filename: str):
    path = os.path.join(_ROOT, "scripts", filename)
    spec = importlib.util.spec_from_file_location(filename, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


o = _load("piloto_sintetico_orquestracao.py")

PRECOS = {"entrada": 1.0, "cache": 0.5, "saida": 2.0}  # US$ por 1M tokens (inventados)


def _uso(entrada=1000, saida=500, cache=0):
    return {"input": entrada, "cached_input": cache, "output": saida, "reasoning": 0}


# ── seed e redação ──────────────────────────────────────────────────────────────────────────────
def test_seed_derivada_estavel_e_distinta():
    assert o.seed_derivada(7, "braco1", 3) == o.seed_derivada(7, "braco1", 3)
    assert o.seed_derivada(7, "braco1", 3) != o.seed_derivada(7, "braco1", 4)
    assert o.seed_derivada(7, "braco1", 3) != o.seed_derivada(8, "braco1", 3)
    assert 0 <= o.seed_derivada(7, "x") < 2**32


def test_redigir_mascara_todos_os_segredos_e_ignora_vazios():
    texto = "chave=abc123 host=recurso.openai.azure.com url=https://recurso.openai.azure.com/x"
    saida = o.redigir(texto, ["abc123", "recurso.openai.azure.com", ""])
    assert "abc123" not in saida and "recurso" not in saida
    assert saida.count("<redigido>") == 3


# ── custo e orçamento ───────────────────────────────────────────────────────────────────────────
def test_custo_usd_desconta_cache_e_sem_preco_devolve_none():
    uso = _uso(entrada=1_000_000, saida=1_000_000, cache=200_000)
    assert o.custo_usd(uso, PRECOS) == pytest.approx(0.8 * 1.0 + 0.2 * 0.5 + 2.0)
    assert o.custo_usd(uso, None) is None


def test_orcamento_projeta_pelo_pior_custo_com_fator_3():
    orc = o.Orcamento(teto_usd=1.0)
    orc.registrar(0.10, n_unidades=10)  # pior unidade 0,01
    assert orc.gasto_usd == pytest.approx(0.10)
    assert orc.cabe(10)  # 0,10 + 10 x 0,01 x 3 = 0,40
    assert not orc.cabe(31)  # 0,10 + 31 x 0,03 = 1,03
    orc.registrar(0.50, n_unidades=10)  # pior unidade passa a 0,05
    assert not orc.cabe(3)  # 0,60 + 3 x 0,15 = 1,05


def test_orcamento_sem_historico_nao_projeta():
    orc = o.Orcamento(teto_usd=1.0)
    assert not orc.tem_historico
    with pytest.raises(ValueError, match="amostra"):
        orc.cabe(5)


def test_orcamento_rejeita_teto_invalido():
    with pytest.raises(ValueError):
        o.Orcamento(teto_usd=0)


# ── rotações com gerador falso ──────────────────────────────────────────────────────────────────
def _rotacoes(n, unidades=5):
    return [{"id": f"r{i:02d}", "n_unidades": unidades, "carga": f"x{i}"} for i in range(n)]


class GeradorFalso:
    def __init__(self, uso=None, segredo=""):
        self.chamadas = []
        self.uso = uso or _uso()
        self.segredo = segredo

    def __call__(self, rotacao):
        self.chamadas.append(rotacao["id"])
        exemplos = [{"texto": f"{rotacao['id']}-{k}"} for k in range(rotacao["n_unidades"])]
        info = {"aviso": f"cliente falou {self.segredo}"} if self.segredo else {}
        return {"exemplos": exemplos, "uso": dict(self.uso), "info": info}


def test_executar_grava_saida_e_registro_por_rotacao(tmp_path):
    ger = GeradorFalso()
    orc = o.Orcamento(teto_usd=10.0)
    r = o.executar_rotacoes(_rotacoes(3), ger, orc, tmp_path, PRECOS, etapa="amostra", limite=3)
    assert r["status"] == "ok" and ger.chamadas == ["r00", "r01", "r02"]
    for i in range(3):
        dados = json.loads((tmp_path / f"saida_r{i:02d}.json").read_text(encoding="utf-8"))
        assert len(dados["exemplos"]) == 5
    reg = json.loads((tmp_path / "registro_execucao.json").read_text(encoding="utf-8"))
    assert [e["id"] for e in reg["etapas"]] == ["r00", "r01", "r02"]
    assert reg["etapas"][0]["custo_usd"] == pytest.approx(o.custo_usd(_uso(), PRECOS))


def test_executar_para_antes_da_chamada_que_passaria_do_teto(tmp_path):
    # cada rotação custa 0,002 = (1000 x 1 + 500 x 2)/1e6; pior unidade 0,0004; a projeção da
    # próxima é gasto + 5 x 0,0004 x 3 = gasto + 0,006. Com teto 0,0125: amostra r00 (0,002),
    # depois r01 (proj. 0,008), r02 (0,010), r03 (0,012) e para antes de r04 (0,014).
    orc = o.Orcamento(teto_usd=0.0125)
    o.executar_rotacoes(_rotacoes(10), GeradorFalso(), orc, tmp_path, PRECOS, etapa="amostra")
    ger = GeradorFalso()
    r = o.executar_rotacoes(_rotacoes(10), ger, orc, tmp_path, PRECOS, etapa="completo")
    assert r["status"] == "teto"
    assert ger.chamadas == ["r01", "r02", "r03"]
    assert orc.gasto_usd == pytest.approx(0.008) and orc.gasto_usd <= 0.0125
    assert not (tmp_path / "saida_r04.json").exists()


def test_executar_completo_exige_preco_e_historico(tmp_path):
    with pytest.raises(ValueError, match="preço"):
        o.executar_rotacoes(
            _rotacoes(2), GeradorFalso(), o.Orcamento(1.0), tmp_path, None, "completo"
        )
    with pytest.raises(ValueError, match="amostra"):
        o.executar_rotacoes(
            _rotacoes(2), GeradorFalso(), o.Orcamento(1.0), tmp_path, PRECOS, "completo"
        )


def test_executar_retoma_sem_refazer_rotacao_pronta(tmp_path):
    orc = o.Orcamento(teto_usd=10.0)
    o.executar_rotacoes(_rotacoes(2), GeradorFalso(), orc, tmp_path, PRECOS, "amostra", limite=2)
    orc2 = o.Orcamento.do_registro(tmp_path / "registro_execucao.json", teto_usd=10.0)
    assert orc2.gasto_usd == pytest.approx(orc.gasto_usd) and orc2.tem_historico
    ger = GeradorFalso()
    r = o.executar_rotacoes(_rotacoes(4), ger, orc2, tmp_path, PRECOS, etapa="completo")
    assert ger.chamadas == ["r02", "r03"] and r["status"] == "ok"


def test_executar_amostra_roda_no_maximo_n_rotacoes(tmp_path):
    ger = GeradorFalso()
    o.executar_rotacoes(_rotacoes(5), ger, o.Orcamento(10.0), tmp_path, PRECOS, "amostra", limite=1)
    assert ger.chamadas == ["r00"]


def test_nenhum_segredo_em_arquivo_gravado(tmp_path, monkeypatch):
    segredo = "valor-secreto-123"
    monkeypatch.setenv("TCC_GERADOR_API_KEY", segredo)
    ger = GeradorFalso(segredo=segredo)
    o.executar_rotacoes(
        _rotacoes(2), ger, o.Orcamento(10.0), tmp_path, PRECOS, "amostra", segredos=[segredo]
    )
    for arquivo in tmp_path.iterdir():
        assert segredo not in arquivo.read_text(encoding="utf-8"), arquivo.name


def test_gravar_json_atomico_redige(tmp_path):
    caminho = tmp_path / "a.json"
    o.gravar_json(caminho, {"k": "tem abc dentro"}, segredos=["abc"])
    assert json.loads(caminho.read_text(encoding="utf-8")) == {"k": "tem <redigido> dentro"}
    assert not list(tmp_path.glob("*.tmp"))


def test_rotacao_com_falha_conta_o_custo_para_e_nao_marca_como_feita(tmp_path):
    class ComFalha(GeradorFalso):
        def __call__(self, rotacao):
            r = super().__call__(rotacao)
            if rotacao["id"] == "r01":
                r["falhas"] = ["análise de fallback"]
            return r

    orc = o.Orcamento(teto_usd=10.0)
    r = o.executar_rotacoes(_rotacoes(3), ComFalha(), orc, tmp_path, PRECOS, "amostra", limite=3)
    assert r["status"] == "falha" and r["feitas"] == 1
    assert orc.gasto_usd == pytest.approx(2 * o.custo_usd(_uso(), PRECOS))  # a falha também custa
    assert not (tmp_path / "saida_r01.json").exists()
    assert (tmp_path / "falhou_r01.json").exists()
    reg = json.loads((tmp_path / "registro_execucao.json").read_text(encoding="utf-8"))
    assert reg["etapas"][-1]["falhas"] == ["análise de fallback"]
    ger = GeradorFalso()  # retomada refaz a rotação que falhou
    o.executar_rotacoes(_rotacoes(3), ger, orc, tmp_path, PRECOS, "completo")
    assert ger.chamadas == ["r01", "r02"]


def test_executar_completo_respeita_limite_por_processo(tmp_path):
    orc = o.Orcamento(teto_usd=10.0)
    o.executar_rotacoes(_rotacoes(6), GeradorFalso(), orc, tmp_path, PRECOS, "amostra", limite=1)
    ger = GeradorFalso()
    r = o.executar_rotacoes(_rotacoes(6), ger, orc, tmp_path, PRECOS, "completo", limite=2)
    assert ger.chamadas == ["r01", "r02"] and r["status"] == "ok" and r["feitas"] == 2
    assert r["pendentes"] == 3


def test_executar_informa_pendentes_e_nada_a_fazer(tmp_path):
    orc = o.Orcamento(teto_usd=10.0)
    r = o.executar_rotacoes(
        _rotacoes(2), GeradorFalso(), orc, tmp_path, PRECOS, "amostra", limite=2
    )
    assert r["pendentes"] == 0
    r = o.executar_rotacoes(_rotacoes(2), GeradorFalso(), orc, tmp_path, PRECOS, "completo")
    assert r["feitas"] == 0 and r["pendentes"] == 0
