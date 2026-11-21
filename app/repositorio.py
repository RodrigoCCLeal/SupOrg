"""Repositório JSON: lê e grava o estado completo num único arquivo."""

import json
import os
from pathlib import Path

from organizador import VERSAO_FORMATO, estado_vazio


class RepositorioJSON:
    def __init__(self, caminho):
        self.caminho = Path(caminho)

    def carregar(self):
        """Devolve o estado salvo; arquivo inexistente equivale a estado vazio."""
        if not self.caminho.exists():
            return estado_vazio()
        with self.caminho.open(encoding="utf-8") as arquivo:
            estado = json.load(arquivo)
        versao = estado.get("versao")
        if versao != VERSAO_FORMATO:
            raise ValueError(
                f"Versão de formato do arquivo de dados não suportada: {versao!r}"
            )
        return estado

    def salvar(self, estado):
        """Grava de forma atômica: escreve num temporário e renomeia."""
        estado = dict(estado, versao=VERSAO_FORMATO)
        temporario = self.caminho.with_name(self.caminho.name + ".tmp")
        with temporario.open("w", encoding="utf-8") as arquivo:
            json.dump(estado, arquivo, ensure_ascii=False, indent=2)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(temporario, self.caminho)
