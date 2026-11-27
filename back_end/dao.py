"""Camada DAO: todo acesso ao SQLite fica concentrado neste arquivo."""
import sqlite3
from pathlib import Path
from datetime import date
from models import Tarefa, Categoria


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "doneup.db"


def conectar():
    """Abre uma conexão com o banco e ativa as chaves estrangeiras."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(DB_PATH)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def inicializar_banco():
    """Cria as tabelas e categorias iniciais quando necessário."""
    with conectar() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL UNIQUE CHECK(length(nome) <= 50)
            );
            CREATE TABLE IF NOT EXISTS tarefas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                categoria_id INTEGER NULL,
                titulo TEXT NOT NULL CHECK(length(titulo) <= 150),
                descricao TEXT,
                prioridade TEXT NOT NULL DEFAULT 'media'
                    CHECK(prioridade IN ('baixa','media','alta')),
                status TEXT NOT NULL DEFAULT 'pendente'
                    CHECK(status IN ('pendente','em_andamento','concluida')),
                data_vencimento TEXT NULL,
                criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(categoria_id) REFERENCES categorias(id) ON DELETE SET NULL
            );
            CREATE INDEX IF NOT EXISTS idx_tarefas_status ON tarefas(status);
            CREATE INDEX IF NOT EXISTS idx_tarefas_vencimento ON tarefas(data_vencimento);
        """)
        for nome in ("Estudos", "Trabalho", "Projetos", "Pessoal"):
            db.execute("INSERT OR IGNORE INTO categorias(nome) VALUES (?)", (nome,))


class TarefaDAO:
    """Data Access Object responsável pelo CRUD de Tarefa."""

    def inserir(self, tarefa):
        with conectar() as conexao:
            cursor = conexao.cursor()
            cursor.execute(
                """INSERT INTO tarefas
                   (categoria_id, titulo, descricao, prioridade, status, data_vencimento)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (tarefa.categoria_id, tarefa.titulo, tarefa.descricao,
                 tarefa.prioridade, tarefa.status, tarefa.data_vencimento)
            )
            conexao.commit()
            return cursor.lastrowid

    def buscar_todas(self, filtros=None):
        filtros = filtros or {}
        sql = """SELECT t.*, c.nome AS categoria
                 FROM tarefas t LEFT JOIN categorias c ON c.id = t.categoria_id
                 WHERE 1=1"""
        parametros = []
        busca = filtros.get("busca", "").strip()
        if busca:
            sql += " AND (t.titulo LIKE ? OR t.descricao LIKE ?)"
            parametros.extend((f"%{busca}%", f"%{busca}%"))
        for campo, coluna in (
            ("status", "t.status"), ("prioridade", "t.prioridade"),
            ("categoria", "t.categoria_id"), ("data", "t.data_vencimento")
        ):
            valor = filtros.get(campo, "")
            if valor:
                sql += f" AND {coluna} = ?"
                parametros.append(valor)
        sql += " ORDER BY t.data_vencimento IS NULL, t.data_vencimento, t.id DESC"
        with conectar() as conexao:
            linhas = conexao.execute(sql, parametros).fetchall()
            return [self._criar_objeto(linha) for linha in linhas]

    def buscar_por_id(self, id_tarefa):
        with conectar() as conexao:
            linha = conexao.execute(
                """SELECT t.*, c.nome AS categoria FROM tarefas t
                   LEFT JOIN categorias c ON c.id=t.categoria_id WHERE t.id=?""",
                (id_tarefa,)
            ).fetchone()
            return self._criar_objeto(linha) if linha else None

    def atualizar(self, id_tarefa, tarefa):
        with conectar() as conexao:
            conexao.execute(
                """UPDATE tarefas SET categoria_id=?, titulo=?, descricao=?,
                   prioridade=?, status=?, data_vencimento=?,
                   atualizado_em=CURRENT_TIMESTAMP WHERE id=?""",
                (tarefa.categoria_id, tarefa.titulo, tarefa.descricao,
                 tarefa.prioridade, tarefa.status, tarefa.data_vencimento, id_tarefa)
            )
            conexao.commit()

    def atualizar_status(self, id_tarefa, status):
        with conectar() as conexao:
            conexao.execute(
                "UPDATE tarefas SET status=?, atualizado_em=CURRENT_TIMESTAMP WHERE id=?",
                (status, id_tarefa)
            )
            conexao.commit()

    def remover(self, id_tarefa):
        with conectar() as conexao:
            conexao.execute("DELETE FROM tarefas WHERE id=?", (id_tarefa,))
            conexao.commit()

    @staticmethod
    def _criar_objeto(linha):
        return Tarefa(
            linha["id"], linha["titulo"], linha["descricao"],
            linha["prioridade"], linha["status"], linha["data_vencimento"],
            linha["categoria_id"], linha["categoria"], linha["criado_em"],
            linha["atualizado_em"]
        )


class CategoriaDAO:
    """Data Access Object responsável pelo CRUD e consultas de Categoria."""

    def buscar_todas(self):
        with conectar() as conexao:
            linhas = conexao.execute(
                """SELECT c.id, c.nome, COUNT(t.id) AS total_tarefas
                   FROM categorias c LEFT JOIN tarefas t ON t.categoria_id=c.id
                   GROUP BY c.id, c.nome ORDER BY c.nome"""
            ).fetchall()
            return [Categoria(r["id"], r["nome"], r["total_tarefas"]) for r in linhas]

    def inserir(self, categoria):
        with conectar() as conexao:
            cursor = conexao.execute("INSERT INTO categorias(nome) VALUES (?)", (categoria.nome,))
            conexao.commit()
            return cursor.lastrowid

    def atualizar(self, id_categoria, categoria):
        with conectar() as conexao:
            conexao.execute("UPDATE categorias SET nome=? WHERE id=?",
                            (categoria.nome, id_categoria))
            conexao.commit()

    def remover(self, id_categoria):
        with conectar() as conexao:
            conexao.execute("DELETE FROM categorias WHERE id=?", (id_categoria,))
            conexao.commit()


class EstatisticasDAO:
    """Consultas agregadas usadas pelo dashboard e pela página de estatísticas."""

    def buscar(self):
        with conectar() as conexao:
            status = {k: 0 for k in ("pendente", "em_andamento", "concluida")}
            status.update({r["status"]: r["total"] for r in conexao.execute(
                "SELECT status, COUNT(*) AS total FROM tarefas GROUP BY status")})
            prioridade = {k: 0 for k in ("baixa", "media", "alta")}
            prioridade.update({r["prioridade"]: r["total"] for r in conexao.execute(
                "SELECT prioridade, COUNT(*) AS total FROM tarefas GROUP BY prioridade")})
            categoria = {r["nome"]: r["total"] for r in conexao.execute(
                """SELECT COALESCE(c.nome,'Sem categoria') AS nome, COUNT(*) AS total
                   FROM tarefas t LEFT JOIN categorias c ON c.id=t.categoria_id
                   GROUP BY c.id,c.nome ORDER BY total DESC""")}
            atrasadas = conexao.execute(
                """SELECT COUNT(*) FROM tarefas
                   WHERE status <> 'concluida' AND data_vencimento < ?""",
                (date.today().isoformat(),)
            ).fetchone()[0]
        total = sum(status.values())
        return {
            "total": total, "status": status, "prioridade": prioridade,
            "categoria": categoria, "atrasadas": atrasadas,
            "porcentagem": round(status["concluida"] * 100 / total) if total else 0
        }


inicializar_banco()
