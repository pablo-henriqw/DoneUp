"""Rotas Flask do DoneUp: camada de apresentação/API."""
from datetime import date
import sqlite3
from flask import Flask, jsonify, request, send_from_directory
from pathlib import Path

from models import Tarefa, Categoria
from dao import TarefaDAO, CategoriaDAO, EstatisticasDAO

BASE_DIR = Path(__file__).resolve().parent.parent
app = Flask(__name__, static_folder=None)

tarefa_dao = TarefaDAO()
categoria_dao = CategoriaDAO()
estatisticas_dao = EstatisticasDAO()


def resposta(dados, status=200):
    return jsonify(dados), status


@app.get("/")
def inicio():
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/<path:caminho>")
def arquivos(caminho):
    if caminho.startswith(("database/", "__pycache__/")) or caminho in ("app.py", "dao.py", "models.py", "requirements.txt"):
        return resposta({"erro": "Arquivo não encontrado."}, 404)
    return send_from_directory(BASE_DIR, caminho)


def validar_tarefa(dados):
    titulo = str(dados.get("titulo", "")).strip()
    descricao = str(dados.get("descricao", "")).strip()
    prioridade = dados.get("prioridade", "media")
    status = dados.get("status", "pendente")
    vencimento = dados.get("data_vencimento") or None
    categoria_id = dados.get("categoria_id") or None

    if not titulo or len(titulo) > 150:
        return None, "Informe um título de até 150 caracteres."
    if prioridade not in ("baixa", "media", "alta"):
        return None, "Prioridade inválida."
    if status not in ("pendente", "em_andamento", "concluida"):
        return None, "Status inválido."
    if vencimento:
        try:
            date.fromisoformat(vencimento)
        except (TypeError, ValueError):
            return None, "Data de vencimento inválida."
    if categoria_id:
        try:
            categoria_id = int(categoria_id)
        except (ValueError, TypeError):
            return None, "Categoria inválida."
        if not any(c.id == categoria_id for c in categoria_dao.buscar_todas()):
            return None, "Categoria inválida."

    return Tarefa(None, titulo, descricao, prioridade, status, vencimento, categoria_id), None


@app.route("/api/tarefas", methods=["GET", "POST"])
def tarefas():
    acao = request.args.get("acao", "")
    dados = request.get_json(silent=True) or {}

    if request.method == "GET" and acao == "listar":
        filtros = {campo: request.args.get(campo, "") for campo in
                   ("busca", "status", "prioridade", "categoria", "data")}
        return resposta({"tarefas": [t.to_dict() for t in tarefa_dao.buscar_todas(filtros)]})

    if request.method != "POST":
        return resposta({"erro": "Método não permitido."}, 405)

    if acao in ("criar", "editar"):
        tarefa, erro = validar_tarefa(dados)
        if erro:
            return resposta({"erro": erro}, 422)
        if acao == "criar":
            id_gerado = tarefa_dao.inserir(tarefa)
            return resposta({"mensagem": "Tarefa criada!", "id": id_gerado}, 201)
        if not dados.get("id"):
            return resposta({"erro": "Informe o ID da tarefa."}, 400)
        tarefa_dao.atualizar(dados["id"], tarefa)
        return resposta({"mensagem": "Tarefa atualizada!"})

    if acao == "mudar_status":
        if dados.get("status") not in ("pendente", "em_andamento", "concluida"):
            return resposta({"erro": "Status inválido."}, 422)
        tarefa_dao.atualizar_status(dados.get("id"), dados["status"])
        return resposta({"mensagem": "Status atualizado!"})

    if acao == "excluir":
        tarefa_dao.remover(dados.get("id"))
        return resposta({"mensagem": "Tarefa excluída."})

    return resposta({"erro": "Ação inválida."}, 400)


@app.route("/api/categorias", methods=["GET", "POST"])
def categorias():
    acao = request.args.get("acao", "")
    dados = request.get_json(silent=True) or {}

    if request.method == "GET" and acao == "listar":
        return resposta({"categorias": [c.to_dict() for c in categoria_dao.buscar_todas()]})

    if request.method != "POST":
        return resposta({"erro": "Método não permitido."}, 405)

    if acao in ("criar", "editar"):
        nome = str(dados.get("nome", "")).strip()
        if not nome or len(nome) > 50:
            return resposta({"erro": "Informe um nome de até 50 caracteres."}, 422)
        try:
            categoria = Categoria(dados.get("id"), nome)
            if acao == "criar":
                categoria_dao.inserir(categoria)
            else:
                categoria_dao.atualizar(dados.get("id"), categoria)
        except sqlite3.IntegrityError:
            return resposta({"erro": "Já existe uma categoria com esse nome."}, 409)
        return resposta({"mensagem": "Categoria salva!"})

    if acao == "excluir":
        categoria_dao.remover(dados.get("id"))
        return resposta({"mensagem": "Categoria excluída."})

    return resposta({"erro": "Ação inválida."}, 400)


@app.get("/api/estatisticas")
def estatisticas():
    return resposta(estatisticas_dao.buscar())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
