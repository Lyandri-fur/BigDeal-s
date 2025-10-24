# config.py

import os
basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev_secret_key')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(basedir, 'uploads')
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # Limite de 4 MB para uploads
    
    # =========================================================
    # NOVAS CONFIGURAÇÕES DO STRIPE (PAGAMENTO)
    # =========================================================
    # Chave Pública (visível no frontend)
    STRIPE_PUBLISHABLE_KEY = 'pk_test_SEU_PUBLIC_KEY_AQUI' 
    
    # Chave Secreta (usada no backend)
    STRIPE_SECRET_KEY = 'sk_test_SEU_SECRET_KEY_AQUI'     
    
    # ID do Preço/Plano criado no painel do Stripe (ex: Plano Mensal R$49,90)
    STRIPE_PRICE_ID = 'price_SEU_PRICE_ID_AQUI'  
    
    # Chave Secreta do Webhook (crucial para segurança, a ser definida no próximo passo)
    STRIPE_WEBHOOK_SECRET = 'whsec_SEU_WEBHOOK_SECRET_AQUI'