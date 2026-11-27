"""Entidades do sistema DoneUp (camada de POO)."""


class Tarefa:
    """Representa uma tarefa, sem conhecer detalhes do banco de dados."""

    def __init__(self, id, titulo, descricao="", prioridade="media",
                 status="pendente", data_vencimento=None, categoria_id=None,
                 categoria=None, criado_em=None, atualizado_em=None):
        self.id = id
        self.titulo = titulo
        self.descricao = descricao
        self.prioridade = prioridade
        self.status = status
        self.data_vencimento = data_vencimento
        self.categoria_id = categoria_id
        self.categoria = categoria
        self.criado_em = criado_em
        self.atualizado_em = atualizado_em

    def marcar_concluida(self):
        self.status = "concluida"

    def to_dict(self):
        return {
            "id": self.id,
            "titulo": self.titulo,
            "descricao": self.descricao,
            "prioridade": self.prioridade,
            "status": self.status,
            "data_vencimento": self.data_vencimento,
            "categoria_id": self.categoria_id,
            "categoria": self.categoria,
            "criado_em": self.criado_em,
            "atualizado_em": self.atualizado_em,
        }


class Categoria:
    """Representa uma categoria de tarefas."""

    def __init__(self, id, nome, total_tarefas=0):
        self.id = id
        self.nome = nome
        self.total_tarefas = total_tarefas

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "total_tarefas": self.total_tarefas,
        }
