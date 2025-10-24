from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, SelectField, FloatField
from flask_wtf.file import FileField, FileAllowed 
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional

# =========================================================
# FORMULÁRIO DE PERFIL (PARA EDIÇÃO)
# =========================================================
class PerfilForm(FlaskForm):
    nome = StringField('Nome', validators=[DataRequired()])
    profissao = StringField('Profissão', validators=[DataRequired()])
    descricao = TextAreaField('Descrição', validators=[DataRequired()])
    telefone = StringField('Telefone')
    cidade = StringField('Cidade')
    categoria = SelectField('Categoria', choices=[('Geral', 'Geral'), 
                                                   ('TI e Tecnologia', 'TI e Tecnologia'), 
                                                   ('Construção e Reparos', 'Construção e Reparos'), 
                                                   ('Serviços Domésticos', 'Serviços Domésticos'), 
                                                   ('Aulas e Consultoria', 'Aulas e Consultoria'), 
                                                   ('Design e Mídia', 'Design e Mídia'), 
                                                   ('Eventos e Festas', 'Eventos e Festas')], 
                            validators=[DataRequired()])
    foto = FileField('Foto do Perfil (opcional)', validators=[
        FileAllowed(['jpg', 'png', 'jpeg', 'gif'], 'Somente imagens são permitidas!')
    ])
    submit = SubmitField('Salvar Perfil')

# =========================================================
# FORMULÁRIO DE LOGIN
# =========================================================
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    senha = PasswordField('Senha', validators=[DataRequired()])
    lembrar_me = BooleanField('Lembrar-me') 
    submit = SubmitField('Entrar') 
    
# =========================================================
# FORMULÁRIO DE REGISTRO - PROFISSIONAL
# =========================================================
class RegistroForm(FlaskForm):
    nome = StringField('Nome Completo', validators=[DataRequired(), Length(min=2, max=100)])
    profissao = StringField('Profissão/Especialidade', validators=[DataRequired(), Length(max=120)])
    descricao = TextAreaField('Descrição do Serviço', validators=[DataRequired(), Length(max=500)])
    telefone = StringField('Telefone (WhatsApp)', validators=[DataRequired(), Length(max=30)])
    cidade = StringField('Sua Cidade', validators=[DataRequired(), Length(max=80)])
    categoria = SelectField('Categoria', choices=[('Geral', 'Geral'), ('TI e Tecnologia', 'TI e Tecnologia'), 
                                                   ('Construção e Reparos', 'Construção e Reparos'), 
                                                   ('Serviços Domésticos', 'Serviços Domésticos'), 
                                                   ('Aulas e Consultoria', 'Aulas e Consultoria'), 
                                                   ('Design e Mídia', 'Design e Mídia'), 
                                                   ('Eventos e Festas', 'Eventos e Festas')], 
                            validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    senha = PasswordField('Senha', validators=[DataRequired(), Length(min=6)])
    confirmar_senha = PasswordField('Confirmar Senha', validators=[DataRequired(), EqualTo('senha')]) # NOME CORRETO
    foto = FileField('Foto de Perfil (Opcional)', validators=[FileAllowed(['jpg', 'png', 'jpeg', 'gif'], 'Somente imagens são permitidas!')])
    submit = SubmitField('Registrar como Profissional')

# =========================================================
# FORMULÁRIO DE REGISTRO - CLIENTE
# =========================================================
class ClienteRegistroForm(FlaskForm):
    nome = StringField('Nome Completo', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    cidade = StringField('Sua Cidade', validators=[Optional(), Length(max=80)])
    senha = PasswordField('Senha', validators=[DataRequired(), Length(min=6)])
    confirmar_senha = PasswordField('Confirmar Senha', validators=[DataRequired(), EqualTo('senha')]) # NOME CORRETO
    submit = SubmitField('Registrar como Cliente')

# =========================================================
# OUTROS FORMULÁRIOS
# =========================================================

class AvaliacaoForm(FlaskForm):
    nota = SelectField('Nota', choices=[(5, '5 Estrelas'), (4, '4 Estrelas'), (3, '3 Estrelas'), (2, '2 Estrelas'), (1, '1 Estrela')], 
                       coerce=int, validators=[DataRequired(), NumberRange(min=1, max=5)])
    comentario = TextAreaField('Comentário', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Enviar Avaliação')
    
class MensagemForm(FlaskForm):
    assunto = StringField('Assunto', validators=[DataRequired(), Length(max=150)])
    corpo = TextAreaField('Mensagem', validators=[DataRequired(), Length(max=1000)])
    submit = SubmitField('Enviar Mensagem')