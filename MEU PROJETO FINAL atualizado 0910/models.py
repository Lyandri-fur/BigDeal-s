from flask_sqlalchemy import SQLAlchemy 
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, func, ForeignKey 
from flask_login import UserMixin 
from sqlalchemy.orm import relationship 
from werkzeug.security import generate_password_hash, check_password_hash 
from datetime import datetime

db = SQLAlchemy() 

class Perfil(db.Model, UserMixin): 
    # =========================================================
    # CAMPOS DE PERFIL
    # =========================================================
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    # ATENÇÃO: Se o perfil for cliente, profissao será 'Cliente' ou similar.
    profissao = db.Column(db.String(120), nullable=False) 
    categoria = db.Column(db.String(80)) 
    telefone = db.Column(db.String(30))
    cidade = db.Column(db.String(80))
    foto = db.Column(db.String(255))
    descricao = db.Column(db.Text)
    criado_em = db.Column(db.DateTime, default=func.now())
    
    # =========================================================
    # CAMPOS PARA AUTENTICAÇÃO E ADMINISTRAÇÃO
    # =========================================================
    email = db.Column(db.String(120), unique=True, nullable=False) 
    senha_hash = db.Column(db.String(255), nullable=False)
    
    is_admin = db.Column(db.Boolean, default=False) 
    is_profissional = db.Column(db.Boolean, default=True) 
    
    # =========================================================
    # CAMPOS DO PLANO
    # =========================================================
    preco_base = db.Column(db.Float) 
    plano_ativo = db.Column(db.Boolean, default=False)
    data_vencimento = db.Column(db.DateTime, nullable=True) 
    destaque = db.Column(db.Boolean, default=False) 
    
    # =========================================================
    # RELACIONAMENTOS (INCLUSÃO CRÍTICA PARA CORRIGIR O ERRO)
    # =========================================================
    
    # 1. Avaliações Recebidas
    avaliacoes = relationship('Avaliacao', backref='perfil_avaliado', lazy=True, 
                              primaryjoin="Perfil.id == Avaliacao.perfil_id", cascade="all, delete-orphan")
                              
    # 2. Avaliações Feitas
    avaliacoes_feitas = relationship('Avaliacao', backref='avaliador_usuario', lazy=True, 
                                     primaryjoin="Perfil.id == Avaliacao.avaliador_id")

    # 3. Mensagens Recebidas: O perfil é o destinatário (backref: destinatario_usuario)
    mensagens_recebidas = relationship('Mensagem', backref='destinatario_usuario', lazy=True, 
                                       primaryjoin="Perfil.id == Mensagem.destinatario_id", cascade="all, delete-orphan")
                                       
    # 4. Mensagens Enviadas: O perfil é o remetente (backref: remetente_usuario)
    mensagens_enviadas = relationship('Mensagem', backref='remetente_usuario', lazy=True, 
                                       primaryjoin="Perfil.id == Mensagem.remetente_id")
    
    # =========================================================
    # MÉTODOS DE SENHA
    # =========================================================
    def set_password(self, password):
        """Criptografa a senha e armazena o hash."""
        self.senha_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verifica a senha usando o hash stored."""
        return check_password_hash(self.senha_hash, password)

    def __repr__(self):
        return f'<Perfil {self.nome} - {self.profissao}>'


# =========================================================
# MODELO: AVALIACAO
# =========================================================
class Avaliacao(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nota = db.Column(db.Integer, nullable=False) # 1 a 5
    comentario = db.Column(db.Text)
    criado_em = db.Column(db.DateTime, default=func.now())
    
    # Chave estrangeira para o perfil que RECEBEU a avaliação
    perfil_id = db.Column(db.Integer, 
                          db.ForeignKey('perfil.id', ondelete='CASCADE'), 
                          nullable=False)
                          
    # Chave estrangeira para o perfil que FEZ a avaliação
    avaliador_id = db.Column(db.Integer, 
                              db.ForeignKey('perfil.id', ondelete='CASCADE'), 
                              nullable=False)
    
    def __repr__(self):
        return f'<Avaliacao {self.id} - Nota: {self.nota}>'


# =========================================================
# MODELO: MENSAGEM DIRETA
# =========================================================
class Mensagem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    # ALTERAÇÃO: ondelete='SET NULL' permite que a mensagem persista mesmo se o remetente sumir.
    # O HTML usa a checagem se o remetente_id (e o objeto relacionado) é nulo.
    remetente_id = db.Column(db.Integer, 
                              db.ForeignKey('perfil.id', ondelete='SET NULL'), 
                              nullable=True)
                              
    # Se o destinatário for deletado, a mensagem é deletada
    destinatario_id = db.Column(db.Integer, 
                                  db.ForeignKey('perfil.id', ondelete='CASCADE'), 
                                  nullable=False)
    
    email_remetente = db.Column(db.String(120), nullable=True) 
    assunto = db.Column(db.String(150), nullable=False)
    corpo = db.Column(db.Text, nullable=False)
    
    criado_em = db.Column(db.DateTime, default=func.now())
    lida = db.Column(db.Boolean, default=False)

    def __repr__(self):
        # MELHORIA: Torna o repr mais seguro caso o remetente_id seja NULL
        remetente_nome = self.remetente_usuario.nome if self.remetente_usuario else 'Removido'
        return f'<Mensagem {self.id} de {remetente_nome} para {self.destinatario_id}>'