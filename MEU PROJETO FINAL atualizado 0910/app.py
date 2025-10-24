import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from werkzeug.utils import secure_filename
from config import Config
# Importações de Formulários e Modelos
from models import db, Perfil, Avaliacao, Mensagem 
from forms import PerfilForm, LoginForm, RegistroForm, AvaliacaoForm, MensagemForm, ClienteRegistroForm 
# Importações adicionais para a nova funcionalidade de Resposta
from flask_wtf import FlaskForm 
from wtforms import TextAreaField, SubmitField 
from wtforms.validators import DataRequired, Length 

from datetime import datetime, timedelta 
from sqlalchemy import or_, func 
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash 
from functools import wraps

# =========================================================
# DEFINIÇÃO DO FORMULÁRIO DE RESPOSTA
# =========================================================

class RespostaMensagemForm(FlaskForm):
    """Formulário para o profissional responder a uma mensagem."""
    corpo = TextAreaField('Sua Resposta', validators=[
        DataRequired('O corpo da mensagem não pode estar vazio.'),
        Length(min=5, max=5000, message='A mensagem deve ter entre 5 e 5000 caracteres.')
    ])
    submit = SubmitField('Enviar Resposta')


# =========================================================
# CONFIGURAÇÃO INICIAL
# =========================================================

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

app = Flask(__name__)
# Certifique-se de que a sua classe Config está no arquivo config.py
try:
    app.config.from_object(Config)
except ImportError:
    print("ERRO: O arquivo config.py com a classe Config não foi encontrado.")
    exit()

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' 
login_manager.login_message = 'Por favor, faça login para acessar esta página.' 

@login_manager.user_loader
def load_user(user_id):
    return Perfil.query.get(int(user_id)) 

with app.app_context():
    db.create_all() 
    
    # -------------------------------------------------------------------
    # BLOCO: CRIAÇÃO DE PERFIS DE TESTE AUTOMÁTICO
    # -------------------------------------------------------------------

    # 1. Perfil de Administrador (Email: admin@servico.com)
    if Perfil.query.filter_by(email='admin@servico.com').first() is None:
        print("Criando perfil de ADMIN (E-mail: admin@servico.com / Senha: 123456)")
        admin_perfil = Perfil(
            nome='Administrador Master', profissao='Admin', 
            email='admin@servico.com', cidade='Internet',
            is_profissional=True, plano_ativo=True, 
            is_admin=True, 
            data_vencimento=datetime.now() + timedelta(days=365) 
        )
        admin_perfil.set_password('123456') 
        db.session.add(admin_perfil)
        db.session.commit()
    
    # 2. Perfil de Profissional de Teste (Email: profissional@teste.com)
    if Perfil.query.filter_by(email='profissional@teste.com').first() is None:
        print("Criando perfil de PROFISSIONAL (E-mail: profissional@teste.com / Senha: 123456)")
        perfil_teste = Perfil(
            nome='Profissional Teste', 
            profissao='Eletricista Certificado', 
            descricao='Profissional de teste criado automaticamente para desenvolvimento. Use este perfil para receber mensagens e avaliações.',
            telefone='(99) 99999-9999', 
            cidade='São Paulo',
            categoria='Construção e Reparos',
            email='profissional@teste.com', 
            is_profissional=True, 
            plano_ativo=True, 
            data_vencimento=datetime.now() + timedelta(days=365)
        )
        perfil_teste.set_password('123456') 
        db.session.add(perfil_teste)
        db.session.commit()
        
    # 3. Perfil de Cliente de Teste (Email: cliente@teste.com)
    if Perfil.query.filter_by(email='cliente@teste.com').first() is None:
        print("Criando perfil de CLIENTE (E-mail: cliente@teste.com / Senha: 123456)")
        cliente_teste = Perfil(
            nome='Cliente Teste', 
            profissao='Cliente', 
            descricao='Usuário para testar a funcionalidade de avaliação e contato.',
            email='cliente@teste.com', 
            cidade='Recife',
            is_profissional=False, 
            plano_ativo=False, 
            data_vencimento=datetime.now()
        )
        cliente_teste.set_password('123456') 
        db.session.add(cliente_teste)
        db.session.commit()
    # -------------------------------------------------------------------

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# =========================================================
# DECORATORS E FUNÇÕES AUXILIARES
# =========================================================

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash('Acesso negado. Você precisa ser um administrador.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def calcular_media_avaliacoes(perfil_id):
    resultado = db.session.query(
        func.avg(Avaliacao.nota), 
        func.count(Avaliacao.id)
    ).filter(Avaliacao.perfil_id == perfil_id).first()
    
    media = round(resultado[0], 1) if resultado[0] else 0.0
    total = resultado[1]
    return media, total

def ativar_plano(perfil, dias=30):
    perfil.plano_ativo = True
    data_vencimento_atual = perfil.data_vencimento or datetime.now()
    
    if data_vencimento_atual < datetime.now():
        perfil.data_vencimento = datetime.now() + timedelta(days=dias)
    else:
        perfil.data_vencimento = data_vencimento_atual + timedelta(days=dias)

    db.session.commit()
    return perfil 

# =========================================================
# ROTAS PRINCIPAIS E DE PERFIL
# =========================================================

@app.route('/')
def index():
    q = request.args.get('q', '')
    cidade = request.args.get('cidade', '')
    categoria = request.args.get('categoria', '') 
    page = request.args.get('page', 1, type=int) 
    
    agora = datetime.now() 
    
    base_query = Perfil.query.filter(
        Perfil.plano_ativo == True,
        Perfil.data_vencimento > agora,
        Perfil.is_admin == False, 
        Perfil.is_profissional == True 
    )

    if q:
        q_like = f"%{q}%"
        base_query = base_query.filter(or_(
            Perfil.nome.ilike(q_like), 
            Perfil.profissao.ilike(q_like), 
            Perfil.descricao.ilike(q_like)
        ))
        
    if cidade:
        base_query = base_query.filter_by(cidade=cidade)
    
    if categoria and categoria != 'Todas':
        base_query = base_query.filter_by(categoria=categoria)
        
    perfis_destacados = base_query.filter(Perfil.destaque == True).all()

    perfis_normais_query = base_query.filter(Perfil.destaque == False).order_by(Perfil.criado_em.desc())
    
    per_page_normal = 12 - len(perfis_destacados)
    if per_page_normal < 1: per_page_normal = 1 

    perfis_normais_paginados = perfis_normais_query.paginate(
        page=page, 
        per_page=per_page_normal, 
        error_out=False
    )
    
    perfis_combinados = perfis_destacados + perfis_normais_paginados.items

    cidades = [c[0] for c in db.session.query(Perfil.cidade).distinct().all() if c[0]]
    categorias_choices = ['Geral', 'TI e Tecnologia', 'Construção e Reparos', 'Serviços Domésticos', 'Aulas e Consultoria', 'Design e Mídia', 'Eventos e Festas'] 

    perfis_com_media = []
    for perfil in perfis_combinados: 
        media, total = calcular_media_avaliacoes(perfil.id)
        setattr(perfil, 'media_avaliacao', media)
        setattr(perfil, 'total_avaliacoes', total)
        perfis_com_media.append(perfil)

    return render_template('index.html', 
                            perfis=perfis_com_media,
                            pagination=perfis_normais_paginados, 
                            cidades=cidades, 
                            q=q, 
                            cidade=cidade,
                            categoria=categoria,
                            categorias_choices=categorias_choices)


@app.route('/novo', methods=['GET', 'POST'])
@admin_required
def novo():
    form = PerfilForm()
    if form.validate_on_submit():
        
        # Lógica de upload de foto para o PerfilForm (usada pelo admin)
        foto_filename = None
        if form.foto.data:
            foto_file = form.foto.data
            if foto_file and allowed_file(foto_file.filename):
                filename = secure_filename(foto_file.filename)
                foto_filename = f"{str(int.from_bytes(os.urandom(6), 'big'))}_{filename}"
                foto_file.save(os.path.join(app.config['UPLOAD_FOLDER'], foto_filename))
        
        perfil = Perfil(
            nome=form.nome.data, profissao=form.profissao.data,
            descricao=form.descricao.data, telefone=form.telefone.data,
            cidade=form.cidade.data, categoria=form.categoria.data,
            foto=foto_filename, 
            plano_ativo=True, 
            data_vencimento=datetime.now() + timedelta(days=30),
            is_profissional=True,
            email=f"admin_created_{datetime.now().timestamp()}@temp.com", # Email temporário
            # Senha temporária, use uma senha segura por padrão
            senha_hash=generate_password_hash("defaultpass") 
        )
        
        db.session.add(perfil)
        db.session.commit()
        flash('Perfil criado com sucesso. O usuário deve atualizar o email e senha.', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('novo.html', form=form)


@app.route('/editar/<int:id>', methods=['GET', 'POST'])
@login_required 
def editar(id):
    perfil = Perfil.query.get_or_404(id)
    
    if perfil.id != current_user.id and not current_user.is_admin:
        flash('Você não tem permissão para editar este perfil.', 'danger')
        return redirect(url_for('perfil', id=perfil.id))
        
    form = PerfilForm(obj=perfil) 
    
    if form.validate_on_submit():
        
        # LÓGICA DE UPLOAD DE FOTO
        if form.foto.data and form.foto.data.filename: 
            foto_file = form.foto.data
            if allowed_file(foto_file.filename):
                filename = secure_filename(foto_file.filename)
                foto_filename = f"{str(int.from_bytes(os.urandom(6), 'big'))}_{filename}"
                
                # Se já houver foto, deleta a antiga
                if perfil.foto and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], perfil.foto)):
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], perfil.foto))
                    
                foto_file.save(os.path.join(app.config['UPLOAD_FOLDER'], foto_filename))
                perfil.foto = foto_filename
        
        # Atualiza os demais dados do formulário
        form.populate_obj(perfil)
        
        db.session.commit()
        flash('Perfil atualizado.', 'success')
        
        if current_user.is_admin:
            return redirect(url_for('admin_dashboard'))
        
        # Redireciona para a página correta após a edição
        if current_user.is_profissional:
            return redirect(url_for('dashboard'))
        else:
            # Clientes são redirecionados para a caixa de entrada
            return redirect(url_for('caixa_entrada'))
        
    return render_template('editar.html', form=form, perfil=perfil)


@app.route('/perfil/<int:id>')
def perfil(id):
    perfil = Perfil.query.get_or_404(id)
    
    # Restrição de visualização de perfis admin
    if perfil.is_admin and not (current_user.is_authenticated and current_user.is_admin):
        flash('Este perfil não pode ser visualizado publicamente.', 'warning')
        return redirect(url_for('index')) 
    
    media_avaliacao, total_avaliacoes = calcular_media_avaliacoes(perfil.id)
    
    # Busca e ordena as avaliações
    avaliacoes = Avaliacao.query.filter_by(perfil_id=id).order_by(Avaliacao.criado_em.desc()).all()
    
    avaliacao_form = AvaliacaoForm()
    mensagem_form = MensagemForm() 
    
    usuario_ja_avaliou = False
    if current_user.is_authenticated:
        if current_user.id != perfil.id and Avaliacao.query.filter_by(perfil_id=id, avaliador_id=current_user.id).first():
            usuario_ja_avaliou = True

    return render_template('perfil.html', 
                            perfil=perfil,
                            media_avaliacao=media_avaliacao,
                            total_avaliacoes=total_avaliacoes,
                            avaliacoes=avaliacoes,
                            avaliacao_form=avaliacao_form,
                            mensagem_form=mensagem_form,
                            usuario_ja_avaliou=usuario_ja_avaliou,
                            now=datetime.now())
    
# ROTA para processar o envio de mensagem direta
@app.route('/contato/<int:id>', methods=['POST'])
@login_required 
def contato(id):
    perfil_destino = Perfil.query.get_or_404(id)
    mensagem_form = MensagemForm()
    
    if current_user.id == perfil_destino.id:
        flash('Você não pode enviar uma mensagem para si mesmo.', 'warning')
        return redirect(url_for('perfil', id=id))

    if mensagem_form.validate_on_submit():
        nova_mensagem = Mensagem(
            remetente_id=current_user.id,
            destinatario_id=perfil_destino.id,
            email_remetente=current_user.email,
            assunto=mensagem_form.assunto.data,
            corpo=mensagem_form.corpo.data
        )
        
        db.session.add(nova_mensagem)
        db.session.commit()
        flash('Sua mensagem foi enviada ao profissional com sucesso!', 'success')
    else:
        for field, errors in mensagem_form.errors.items():
            for error in errors:
                flash(f'Erro no campo {getattr(mensagem_form, field).label.text}: {error}', 'danger')
        
    return redirect(url_for('perfil', id=id))


# =========================================================
# ROTAS DE AUTENTICAÇÃO
# =========================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin: 
            return redirect(url_for('admin_dashboard'))
        
        # REDIRECIONAMENTO CRÍTICO: Profissional vs Cliente
        if current_user.is_profissional:
            return redirect(url_for('dashboard')) # Profissionais vão para o Dashboard completo
        else:
            return redirect(url_for('caixa_entrada')) # Clientes vão para a Caixa de Entrada simplificada
    
    form = LoginForm()
    
    if form.validate_on_submit():
        user = Perfil.query.filter_by(email=form.email.data).first()
        
        if user and user.check_password(form.senha.data):
            login_user(user, remember=form.lembrar_me.data) 
            flash(f'Bem-vindo(a), {user.nome}!', 'success')
            
            next_page = request.args.get('next')
            if next_page: 
                return redirect(next_page)
            
            # REDIRECIONAMENTO CRÍTICO APÓS LOGIN: Profissional vs Cliente
            if user.is_admin: 
                return redirect(url_for('admin_dashboard'))
            elif user.is_profissional:
                return redirect(url_for('dashboard')) # Profissional
            else: 
                return redirect(url_for('caixa_entrada')) # Cliente
        else:
            flash('Login Inválido. Verifique o email e senha.', 'danger')
            
    return render_template('login.html', form=form)


@app.route('/registro')
def registro():
    return render_template('registro_escolha.html')


@app.route('/registro/profissional', methods=['GET', 'POST'])
def registro_profissional():
    form = RegistroForm()
    if form.validate_on_submit():
        if Perfil.query.filter_by(email=form.email.data).first():
            flash('Este email já está cadastrado.', 'danger')
            return redirect(url_for('registro_profissional'))
        
        # LÓGICA DE UPLOAD DE FOTO PARA O REGISTRO DE PROFISSIONAL
        foto_filename = None
        if form.foto.data and form.foto.data.filename:
            foto_file = form.foto.data
            if allowed_file(foto_file.filename):
                filename = secure_filename(foto_file.filename)
                foto_filename = f"{str(int.from_bytes(os.urandom(6), 'big'))}_{filename}"
                foto_file.save(os.path.join(app.config['UPLOAD_FOLDER'], foto_filename))
        
        perfil = Perfil(nome=form.nome.data, profissao=form.profissao.data,
                             descricao=form.descricao.data, telefone=form.telefone.data,
                             cidade=form.cidade.data, categoria=form.categoria.data,
                             email=form.email.data,
                             plano_ativo=False, 
                             data_vencimento=datetime.now(), 
                             foto=foto_filename, 
                             is_admin=False,
                             is_profissional=True) 
        
        perfil.set_password(form.senha.data)
        
        db.session.add(perfil)
        db.session.commit()
        
        ativar_plano(perfil, dias=30)
        
        flash('Cadastro de Profissional realizado com sucesso! Seu perfil está ativo com um teste grátis. Por favor, faça login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('registro.html', form=form, is_profissional_form=True) 
    
@app.route('/registro/cliente', methods=['GET', 'POST'])
def registro_cliente():
    form = ClienteRegistroForm() 
    
    if form.validate_on_submit():
        if Perfil.query.filter_by(email=form.email.data).first():
            flash('Este email já está cadastrado.', 'danger')
            return redirect(url_for('registro_cliente'))
        
        # Valores padrão para Cliente 
        perfil = Perfil(
            nome=form.nome.data, email=form.email.data, profissao='Cliente', 
            descricao='Usuário cliente.', telefone='', cidade=form.cidade.data, 
            categoria='Cliente', plano_ativo=False, data_vencimento=datetime.now(), 
            foto=None, is_admin=False, is_profissional=False 
        ) 
        
        perfil.set_password(form.senha.data)
        
        db.session.add(perfil)
        db.session.commit()
        
        flash('Cadastro de Cliente realizado com sucesso! Faça login para começar a buscar serviços.', 'success')
        return redirect(url_for('login'))
        
    return render_template('registro.html', form=form, is_profissional_form=False)

@app.route('/logout')
@login_required 
def logout():
    logout_user()
    flash('Você saiu da sua conta.', 'info')
    return redirect(url_for('index'))

# =========================================================
# ROTAS DASHBOARD E MENSAGENS
# =========================================================

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    if current_user.is_admin: 
        return redirect(url_for('admin_dashboard'))
    
    # REDIRECIONAMENTO DE CLIENTES: Se não for profissional, envia para a Caixa de Entrada
    if not current_user.is_profissional:
        flash('Você foi redirecionado para a sua Caixa de Entrada.', 'info')
        return redirect(url_for('caixa_entrada'))
    
    # Lógica APENAS para PROFISSIONAIS:
    # Busca todas as mensagens ONDE o destinatário é o usuário logado.
    mensagens_recebidas = Mensagem.query.filter(
        Mensagem.destinatario_id == current_user.id
    ).order_by(Mensagem.criado_em.desc()).all()
    
    # Cria uma instância do formulário de resposta para o modal no template
    form_resposta = RespostaMensagemForm() 
    
    # Adicionamos a variável 'now' para o bloco de checagem do plano no HTML
    return render_template('dashboard.html', 
                            mensagens_recebidas=mensagens_recebidas,
                            form_resposta=form_resposta, 
                            now=datetime.now())

# =========================================================
# ROTA: Caixa de Entrada do Cliente
# =========================================================

@app.route('/caixa_entrada')
@login_required
def caixa_entrada():
    """
    Exibe todas as mensagens recebidas pelo usuário (principalmente Clientes).
    """
    # REDIRECIONAMENTO DE PROFISSIONAIS: Se for profissional, envia para o Dashboard
    if current_user.is_profissional:
        flash('Você foi redirecionado para o seu Painel de Profissional.', 'info')
        return redirect(url_for('dashboard'))
    
    # Busca TODAS as mensagens recebidas pelo usuário logado (cliente)
    mensagens_recebidas = Mensagem.query.filter_by(destinatario_id=current_user.id).order_by(Mensagem.criado_em.desc()).all()
    
    # O modal de resposta precisa deste formulário, instancie-o aqui.
    form_resposta = RespostaMensagemForm() 
    
    # Renderiza o template 'caixa_entrada.html' que é o painel simplificado
    return render_template('caixa_entrada.html', 
                            mensagens_recebidas=mensagens_recebidas,
                            form_resposta=form_resposta)


# =========================================================
# ROTA: Responder Mensagem (DM Interna)
# =========================================================

@app.route('/responder_mensagem/<int:mensagem_id>', methods=['POST'])
@login_required
def responder_mensagem(mensagem_id):
    form = RespostaMensagemForm()
    
    # 1. Processa a resposta
    if form.validate_on_submit():
        # Encontra a mensagem original
        mensagem_original = Mensagem.query.get_or_404(mensagem_id)
        
        # Garante que o usuário logado é o DESTINATÁRIO original da mensagem
        if mensagem_original.destinatario_id != current_user.id:
            flash('Você não tem permissão para responder a esta mensagem, pois não foi o destinatário original.', 'danger')
            
            # Redireciona para o painel apropriado em caso de erro
            return redirect(url_for('dashboard') if current_user.is_profissional else url_for('caixa_entrada'))

        # O destinatário da NOVA mensagem deve ser o remetente da mensagem original.
        destinatario_id = mensagem_original.remetente_id
        
        # Só permite a resposta se o remetente original for um usuário cadastrado
        if destinatario_id:
            destinatario_usuario = Perfil.query.get(destinatario_id)
            if not destinatario_usuario:
                flash('Não é possível responder. O usuário remetente não está mais cadastrado.', 'warning')
                return redirect(url_for('dashboard') if current_user.is_profissional else url_for('caixa_entrada'))
                
            # Criação da Mensagem de Resposta
            nova_mensagem = Mensagem(
                remetente_id=current_user.id,
                destinatario_id=destinatario_id,
                email_remetente=current_user.email,
                assunto=f'RESPOSTA: {mensagem_original.assunto}', 
                corpo=form.corpo.data,
                lida=False
            )

            db.session.add(nova_mensagem)
            
            # Marca a mensagem original como lida
            if not mensagem_original.lida:
                mensagem_original.lida = True
                
            db.session.commit()
            
            flash(f'Resposta enviada com sucesso para {destinatario_usuario.nome}!', 'success')
            
        else:
            # Caso o remetente original não seja um usuário cadastrado
            flash('Não é possível responder a esta mensagem, pois o remetente original não é um usuário cadastrado (DM).', 'warning')

    else:
        # Se a validação falhar (corpo vazio, etc.)
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'Erro ao enviar resposta no campo {getattr(form, field).label.text}: {error}', 'danger')

    # REDIRECIONAMENTO CRÍTICO: Após responder, volta para o painel correto
    if current_user.is_profissional:
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('caixa_entrada'))


# =========================================================
# ROTAS ADMINISTRAÇÃO 
# =========================================================

@app.route('/admin')
@admin_required
def admin_dashboard():
    perfis = Perfil.query.order_by(Perfil.criado_em.desc()).all()

    perfis_com_media = []
    for perfil in perfis:
        media, total = calcular_media_avaliacoes(perfil.id)
        setattr(perfil, 'media_avaliacao', media)
        setattr(perfil, 'total_avaliacoes', total)
        perfis_com_media.append(perfil)
        
    return render_template('admin_dashboard.html', perfis=perfis_com_media, now=datetime.now())

@app.route('/admin/destaque/<int:id>/<action>', methods=['POST'])
@admin_required
def admin_toggle_destaque(id, action):
    perfil = Perfil.query.get_or_404(id)
    if action == 'ativar': perfil.destaque = True; flash(f'Perfil de **{perfil.nome}** destacado!', 'success')
    elif action == 'desativar': perfil.destaque = False; flash(f'Destaque do perfil de **{perfil.nome}** removido.', 'info')
    else: flash('Ação inválida.', 'danger')
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/plano/<int:id>/<int:dias>', methods=['POST'])
@admin_required
def admin_ativar_plano(id, dias):
    perfil = Perfil.query.get_or_404(id)
    perfil_atualizado = ativar_plano(perfil, dias=dias) 
    flash(f'Plano do perfil **{perfil_atualizado.nome}** ativado por {dias} dias.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/remover/<int:id>', methods=['POST'])
@login_required 
def remover(id):
    perfil = Perfil.query.get_or_404(id)
    if perfil.id != current_user.id and not current_user.is_admin:
        flash('Você não tem permissão para remover este perfil.', 'danger')
        return redirect(url_for('perfil', id=perfil.id))
        
    # Lógica para remover a foto do disco
    if perfil.foto and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], perfil.foto)):
        try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], perfil.foto))
        except Exception: pass
            
    db.session.delete(perfil)
    db.session.commit()
    flash('Perfil removido.', 'info')
    
    if perfil.id == current_user.id: 
        logout_user()
        return redirect(url_for('index'))
        
    return redirect(url_for('admin_dashboard') if current_user.is_admin else url_for('index'))

@app.route('/avaliar/<int:id>', methods=['POST'])
@login_required 
def avaliar(id):
    perfil = Perfil.query.get_or_404(id)
    avaliacao_form = AvaliacaoForm()
    
    if current_user.id == perfil.id:
        flash('Você não pode avaliar seu próprio perfil.', 'danger')
        return redirect(url_for('perfil', id=perfil.id))
        
    if Avaliacao.query.filter_by(perfil_id=id, avaliador_id=current_user.id).first():
        flash('Você já avaliou este perfil.', 'warning')
        return redirect(url_for('perfil', id=perfil.id))
        
    if avaliacao_form.validate_on_submit():
        nova_avaliacao = Avaliacao(
            perfil_id=id,
            avaliador_id=current_user.id,
            nota=avaliacao_form.nota.data,
            comentario=avaliacao_form.comentario.data
        )
        
        db.session.add(nova_avaliacao)
        db.session.commit()
        flash('Sua avaliação foi enviada com sucesso!', 'success')
        
    else:
        for field, errors in avaliacao_form.errors.items():
            for error in errors:
                flash(f'Erro no campo {getattr(avaliacao_form, field).label.text}: {error}', 'danger')
    
    return redirect(url_for('perfil', id=perfil.id))


# =========================================================
# ROTAS ESTÁTICAS
# =========================================================

@app.route('/sobre')
def sobre():
    return render_template('sobre.html')

@app.route('/termos')
def termos():
    return render_template('termos.html')

if __name__ == '__main__':
    app.run(debug=True)