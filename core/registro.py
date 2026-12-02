"""Modelo usado para cadastrar uma automação no painel."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Automacao:
    chave: str          # identificador único (usado na URL e no estado)
    titulo: str
    descricao: str
    categoria: str
    tecnologia: str
    icone: str          # ícone Material, ex.: ":material/assignment_ind:"
    pagina: str         # caminho do script da página, relativo ao app.py
    # True: tem botão de ativar/desativar (roda sozinha dentro do robo.py).
    ativavel: bool = True
