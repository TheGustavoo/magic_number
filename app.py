from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

# Página inicial
@app.route('/')
def home():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Planilha Coqueiro - Número Mágico</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #f0f0f0; }
            .container { background: white; padding: 30px; border-radius: 10px; max-width: 600px; margin: 0 auto; }
            h1 { color: #333; }
            .button { background: #ff4b4b; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🎯 Planilha Coqueiro - Número Mágico</h1>
            <p>Bem-vindo ao sistema!</p>
            <p>Em breve suas funcionalidades estarão disponíveis aqui.</p>
        </div>
    </body>
    </html>
    '''

# API de teste
@app.route('/api')
def api():
    return jsonify({"status": "ok", "message": "API funcionando!"})

if __name__ == '__main__':
    app.run(debug=True)
