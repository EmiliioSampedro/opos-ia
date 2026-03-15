"""
API PRODUCCIÓN - Buscador Semántico Oposiciones
Versión completa con botones, filtros, sinopsis, artículos relacionados y MODAL
"""

import logging
import sys
import traceback
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from motor_sparse import MotorSparseOposiciones

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('/var/www/oposiciones/api_error.log')
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# HTML con interfaz de usuario mejorada
HTML_INTERFAZ = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Buscador Semántico - Oposiciones</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 1400px; margin: 0 auto; }
        .main-header {
            background: white;
            border-radius: 20px;
            padding: 12px;
            margin-bottom: 4px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        h1 {
            color: #2c3e50;
            text-align: center;
            margin-bottom: 10px;
            font-size: 1.5em;
        }
        .search-box {
            display: flex;
            gap: 10px;
            margin-bottom: 10px;
        }
        .search-box input {
            flex: 1;
            padding: 8px;
            font-size: 16px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            transition: border-color 0.3s;
        }
        .search-box input:focus {
            outline: none;
            border-color: #667eea;
        }
        .search-box button {
            padding: 10px 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
            transition: transform 0.2s;
        }
        .search-box button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        
        /* FILTROS POR FUENTE */
        .filtros-section {
            background: white;
            border-radius: 15px;
            padding: 10px;
            margin-bottom: 10px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        .filtros-title {
            font-weight: bold;
            margin-bottom: 6px;
            color: #2c3e50;
            font-size: 1.1em;
        }
        .filtros-grid {
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            align-items: center;
        }
        .filtro-item {
            display: flex;
            align-items: center;
            gap: 5px;
            cursor: pointer;
            font-size: 1em;
        }
        .filtro-item input {
            width: 18px;
            height: 18px;
            accent-color: #667eea;
        }
        
        /* BOTONES TEMÁTICOS */
        .botones-section {
            background: white;
            border-radius: 15px;
            padding: 10px;
            margin-bottom: 6px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        .botones-grid {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }
        .tema-btn {
            padding: 4px 10px;
            background: #f0f4f8;
            border: 2px solid #e2e8f0;
            border-radius: 30px;
            cursor: pointer;
            transition: all 0.3s;
            font-size: 0.95em;
        }
        .tema-btn:hover {
            border-color: #667eea;
            background: #edf2f7;
            transform: translateY(-2px);
        }
        
        /* RESULTADOS - GRID 2 COLUMNAS */
        .resultados-section {
            background: white;
            border-radius: 20px;
            padding: 12px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        .resultados-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-top: 10px;
        }
        .resultado {
            background: #f8f9fa;
            padding: 10px;
            margin: 0;
            border-radius: 10px;
            border-left: 4px solid #667eea;
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
            height: fit-content;
            break-inside: avoid;
        }
        .resultado-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            flex-wrap: wrap;
            gap: 10px;
        }
        .articulo {
            font-weight: bold;
            color: #667eea;
            font-size: 1.2em;
        }
        .badge {
            background: #e2e8f0;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
            color: #2d3748;
        }
        .titulo {
            color: #2c3e50;
            font-style: italic;
            margin-bottom: 10px;
        }
        .texto {
            color: #34495e;
            line-height: 1.6;
            margin: 15px 0;
            padding: 15px;
            background: white;
            border-radius: 8px;
        }
        .texto-cortado {
            cursor: pointer;
            transition: background-color 0.3s;
        }
        .texto-cortado:hover {
            background-color: #e9ecef;
        }
        .relevancia {
            color: #27ae60;
            font-weight: bold;
            display: inline-block;
            padding: 5px 15px;
            background: #e8f8f5;
            border-radius: 20px;
        }
        .sinopsis {
            background: #e3f2fd;
            padding: 10px;
            border-radius: 5px;
            margin: 10px 0;
            font-size: 0.9em;
        }
        .sinopsis-cortada {
            cursor: pointer;
            transition: background-color 0.3s;
        }
        .sinopsis-cortada:hover {
            background-color: #d1e0f0;
        }
        .concordancias {
            margin: 10px 0;
            font-size: 0.9em;
        }
        .concordancias a {
            color: #667eea;
            text-decoration: none;
            margin-right: 5px;
        }
        .concordancias a:hover {
            text-decoration: underline;
        }
        .loading {
            text-align: center;
            padding: 30px;
            color: #667eea;
        }
        .error {
            background: #ffebee;
            color: #c62828;
            padding: 20px;
            border-radius: 10px;
            border-left: 4px solid #c62828;
        }
        
        /* MODAL */
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.7);
            overflow: auto;
        }
        .modal-content {
            background-color: #fefefe;
            margin: 5% auto;
            padding: 25px;
            border-radius: 15px;
            width: 80%;
            max-width: 900px;
            max-height: 80vh;
            overflow-y: auto;
            box-shadow: 0 5px 30px rgba(0,0,0,0.3);
            position: relative;
        }
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }
        .modal-header h2 {
            color: #2c3e50;
            margin: 0;
            font-size: 1.8em;
        }
        .modal-badge {
            background: #667eea;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 1em;
        }
        .close-modal {
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
            transition: color 0.3s;
        }
        .close-modal:hover {
            color: #667eea;
        }
        .modal-body {
            line-height: 1.8;
            font-size: 1.1em;
            color: #34495e;
        }
        .modal-sinopsis {
            background: #e3f2fd;
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
            border-left: 4px solid #2196f3;
        }
        .modal-titulo {
            color: #2c3e50;
            font-style: italic;
            margin-bottom: 15px;
            font-size: 1.2em;
        }
        .modal-texto {
            background: #f8f9fa;
            padding: 25px;
            border-radius: 10px;
            white-space: pre-wrap;
            font-family: 'Georgia', serif;
        }
        .modal-concordancias {
            margin-top: 20px;
            padding: 15px;
            background: #f0f4f8;
            border-radius: 8px;
        }
        .modal-concordancias a {
            color: #667eea;
            text-decoration: none;
            margin-right: 10px;
            display: inline-block;
            padding: 5px 10px;
            background: white;
            border-radius: 15px;
            border: 1px solid #667eea;
        }
        .modal-concordancias a:hover {
            background: #667eea;
            color: white;
        }
        
        @media (max-width: 768px) {
            .resultados-grid {
                grid-template-columns: 1fr;
            }
            .modal-content {
                width: 95%;
                margin: 10% auto;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="main-header">
            <h1>📚 Buscador Semántico</h1>
            <div class="search-box">
                <input type="text" id="consulta" placeholder="Ej: defensor del pueblo, igualdad, libertad de expresión...">
                <button onclick="buscar()">Buscar</button>
            </div>
            
            <!-- FILTROS POR FUENTE -->
            <div class="filtros-section">
                <div class="filtros-title">🔍 Filtrar por fuente:</div>
                <div class="filtros-grid">
                    <label class="filtro-item"><input type="checkbox" id="filtro_todos" checked onclick="toggleTodos()"> 🌐 Todos</label>
                    <label class="filtro-item"><input type="checkbox" id="filtro_constitucion" class="filtro" checked> 📜 Constitución</label>
                    <label class="filtro-item"><input type="checkbox" id="filtro_congreso" class="filtro" checked> 📘 Congreso</label>
                    <label class="filtro-item"><input type="checkbox" id="filtro_senado" class="filtro" checked> 📗 Senado</label>
                    <label class="filtro-item"><input type="checkbox" id="filtro_igualdad" class="filtro" checked> 📙 Ley Igualdad</label>
                </div>
            </div>
            
            <!-- BOTONES TEMÁTICOS -->
            <div class="botones-section">
                <div class="filtros-title">⚡ Búsquedas rápidas:</div>
                <div class="botones-grid">
                    <span class="tema-btn" onclick="buscarTema('defensor del pueblo')">🛡️ Defensor</span>
                    <span class="tema-btn" onclick="buscarTema('libertad de expresión')">🗣️ Libertad expresión</span>
                    <span class="tema-btn" onclick="buscarTema('tribunal constitucional')">⚖️ Tribunal Constitucional</span>
                    <span class="tema-btn" onclick="buscarTema('cortes generales')">🏛️ Cortes Generales</span>
                    <span class="tema-btn" onclick="buscarTema('derechos fundamentales')">📜 Derechos</span>
                    <span class="tema-btn" onclick="buscarTema('igualdad de oportunidades')">⚖️ Igualdad</span>
                    <span class="tema-btn" onclick="buscarTema('acoso sexual')">⚠️ Acoso</span>
                </div>
            </div>
        </div>
        
        <!-- RESULTADOS -->
        <div class="resultados-section" id="resultadosSection">
            <div id="resultados"></div>
            <div class="loading" id="loading" style="display: none;">🔍 Buscando...</div>
        </div>
    </div>

    <!-- MODAL -->
    <div id="modal" class="modal" onclick="if(event.target==this) cerrarModal()">
        <div class="modal-content">
            <div class="modal-header">
                <h2 id="modal-titulo">Artículo</h2>
                <span class="modal-badge" id="modal-badge">CE</span>
                <span class="close-modal" onclick="cerrarModal()">&times;</span>
            </div>
            <div class="modal-body">
                <div id="modal-titulo-completo" class="modal-titulo"></div>
                <div id="modal-sinopsis" class="modal-sinopsis" style="display: none;"></div>
                <div id="modal-texto" class="modal-texto"></div>
                <div id="modal-concordancias" class="modal-concordancias" style="display: none;"></div>
            </div>
        </div>
    </div>

    <script>
        // ============================================
        // FUNCIONES DE FILTROS
        // ============================================
        function getFiltrosActivos() {
            const todosChecked = document.getElementById('filtro_todos').checked;
            const constitucionChecked = document.getElementById('filtro_constitucion').checked;
            const congresoChecked = document.getElementById('filtro_congreso').checked;
            const senadoChecked = document.getElementById('filtro_senado').checked;
            const igualdadChecked = document.getElementById('filtro_igualdad').checked;
            
            if (todosChecked || (constitucionChecked && congresoChecked && senadoChecked && igualdadChecked)) {
                return { usarTodos: true, ambitos: ['todos'] };
            }
            
            const ambitos = [];
            if (constitucionChecked) ambitos.push('constitucion');
            if (congresoChecked) ambitos.push('reglamento_congreso');
            if (senadoChecked) ambitos.push('reglamento_senado');
            if (igualdadChecked) ambitos.push('ley_igualdad');
            
            return {
                usarTodos: ambitos.length === 0,
                ambitos: ambitos.length > 0 ? ambitos : ['todos']
            };
        }

        function toggleTodos() {
            const todosChecked = document.getElementById('filtro_todos').checked;
            document.querySelectorAll('.filtro').forEach(cb => cb.checked = todosChecked);
        }

        function buscarTema(tema) {
            document.getElementById('consulta').value = tema;
            buscar();
        }

        // ============================================
        // FUNCIONES DEL MODAL
        // ============================================
        function abrirModal(articulo, tipo, titulo, textoCompleto, sinopsis, concordancias) {
            console.log("📋 Abriendo modal - Artículo:", articulo, "Tipo:", tipo);
            
            document.getElementById('modal-titulo').textContent = `Artículo ${articulo}`;
            
            let abrev = '?';
            if (tipo === 'constitucion') abrev = 'CE';
            else if (tipo === 'reglamento_congreso') abrev = 'RC';
            else if (tipo === 'reglamento_senado') abrev = 'RS';
            else if (tipo === 'ley_igualdad') abrev = 'LI';
            document.getElementById('modal-badge').textContent = abrev;
            
            document.getElementById('modal-titulo-completo').textContent = titulo || '';
            
            const sinopsisDiv = document.getElementById('modal-sinopsis');
            if (sinopsis && sinopsis !== 'null' && sinopsis !== 'undefined') {
                sinopsisDiv.style.display = 'block';
                sinopsisDiv.innerHTML = `<strong>📘 Sinopsis:</strong> ${sinopsis}`;
            } else {
                sinopsisDiv.style.display = 'none';
            }
            
            document.getElementById('modal-texto').innerHTML = textoCompleto.replace(/\\n/g, '<br>');
            
            const concordanciasDiv = document.getElementById('modal-concordancias');
            if (concordancias && concordancias.length > 0) {
                concordanciasDiv.style.display = 'block';
                let html = '<strong>🔗 Artículos relacionados:</strong> ';
                concordancias.forEach(art => {
                    html += `<a href="#" onclick="event.preventDefault(); buscarTema('artículo ${art}'); return false;">${art}</a> `;
                });
                concordanciasDiv.innerHTML = html;
            } else {
                concordanciasDiv.style.display = 'none';
            }
            
            document.getElementById('modal').style.display = 'block';
        }

        function cerrarModal() {
            document.getElementById('modal').style.display = 'none';
        }

        // Cerrar modal con tecla ESC
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                cerrarModal();
            }
        });

        // ============================================
        // FUNCIÓN PRINCIPAL DE BÚSQUEDA
        // ============================================
        async function buscar() {
            const consulta = document.getElementById('consulta').value;
            if (!consulta) {
                alert('Por favor, introduce una consulta');
                return;
            }
            
            console.log("🔍 Buscando:", consulta);
            
            const filtros = getFiltrosActivos();
            console.log("📌 Filtros activos:", filtros.ambitos);
            
            document.getElementById('loading').style.display = 'block';
            document.getElementById('resultados').innerHTML = '';
            
            try {
                const res = await fetch('/api/buscar', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        consulta: consulta,
                        top_k: 10,
                        ambitos: filtros.ambitos
                    })
                });
                
                const data = await res.json();
                console.log("✅ Respuesta recibida:", data.resultados?.length || 0, "resultados");
                
                if (data.error) throw new Error(data.error);
                
                let html = '';
                if (data.resultados && data.resultados.length > 0) {
                    html = '<div class="resultados-grid">';
                    
                    data.resultados.forEach((r, index) => {
                        // Escapar caracteres para el onclick
                        const articuloEscapado = String(r.articulo || '').replace(/'/g, "\\'").replace(/"/g, '&quot;');
                        const tituloEscapado = String(r.titulo || '').replace(/'/g, "\\'").replace(/"/g, '&quot;');
                        const textoCompletoEscapado = String(r.texto_completo || r.texto || '').replace(/'/g, "\\'").replace(/"/g, '&quot;').replace(/\\n/g, '\\\\n');
                        const sinopsisEscapada = String(r.sinopsis || '').replace(/'/g, "\\'").replace(/"/g, '&quot;');
                        const concordanciasJson = JSON.stringify(r.concordancias || []).replace(/'/g, "\\'");
                        
                        // Iconos y abreviaturas
                        let icono = '📄', abrev = '?';
                        if (r.tipo === 'constitucion') { icono = '📜'; abrev = 'CE'; }
                        else if (r.tipo === 'reglamento_congreso') { icono = '📘'; abrev = 'RC'; }
                        else if (r.tipo === 'reglamento_senado') { icono = '📗'; abrev = 'RS'; }
                        else if (r.tipo === 'ley_igualdad') { icono = '📙'; abrev = 'LI'; }
                        
                        // Construir onclick de forma segura
                        const onclickTexto = `abrirModal('${articuloEscapado}', '${r.tipo}', '${tituloEscapado}', '${textoCompletoEscapado}', '${sinopsisEscapada}', ${concordanciasJson})`;
                        
                        // Sinopsis (si existe)
                        let sinopsisHtml = '';
                        if (r.sinopsis) {
                            sinopsisHtml = `<div class="sinopsis sinopsis-cortada" onclick="${onclickTexto}"><small>📘 ${r.sinopsis}</small></div>`;
                        }
                        
                        // Concordancias
                        let concordanciasHtml = '';
                        if (r.concordancias && r.concordancias.length > 0) {
                            concordanciasHtml = '<div class="concordancias"><small>🔗 Artículos relacionados: ';
                            r.concordancias.forEach(art => {
                                concordanciasHtml += `<a href="#" onclick="event.preventDefault(); buscarTema('artículo ${art}'); return false;">${art}</a> `;
                            });
                            concordanciasHtml += '</small></div>';
                        }
                        
                        html += `<div class="resultado">
                            <div class="resultado-header">
                                <span class="articulo">${icono} Artículo ${r.articulo}</span>
                                <span class="badge">${abrev}</span>
                            </div>
                            <div class="titulo">${r.titulo || ''}</div>
                            <div class="texto texto-cortado" onclick="${onclickTexto}">${r.texto}</div>
                            ${sinopsisHtml}
                            ${concordanciasHtml}
                            <span class="relevancia">Relevancia: ${(r.similitud * 100).toFixed(1)}%</span>
                        </div>`;
                    });
                    
                    html += '</div>';
                } else {
                    html = '<div class="error">No se encontraron resultados</div>';
                }
                
                document.getElementById('resultados').innerHTML = html;
                
            } catch (error) {
                console.error("❌ Error en búsqueda:", error);
                document.getElementById('resultados').innerHTML = `<div class="error">❌ Error: ${error.message}</div>`;
            } finally {
                document.getElementById('loading').style.display = 'none';
            }
        }

        console.log("✅ JavaScript cargado correctamente");
    </script>
        <!-- ASISTENTE FLOTANTE -->
        <div class="chat-flotante" id="chatFlotante">
            <div class="chat-header" onclick="toggleChat()">
                <span>🤖 Asistente Jurídico</span>
                <span class="chat-toggle">▼</span>
            </div>
            <div class="chat-body" id="chatBody" style="display: none;">
                <div class="chat-mensajes" id="chatMensajes">
                    <div class="mensaje-bienvenida">
                        👋 Hola, soy tu asistente jurídico. Puedes preguntarme sobre:
                        <ul>
                            <li>Artículos de la Constitución</li>
                            <li>Ley de Igualdad</li>
                            <li>Reglamentos del Congreso y Senado</li>
                        </ul>
                    </div>
                </div>
                <div class="chat-input">
                    <input type="text" id="chatPregunta" placeholder="Escribe tu pregunta...">
                    <button onclick="enviarPregunta()">Enviar</button>
                </div>
            </div>
        </div>

        <style>
        .chat-flotante {
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 350px;
            z-index: 1000;
            font-family: 'Segoe UI', sans-serif;
            box-shadow: 0 5px 30px rgba(0,0,0,0.2);
            border-radius: 15px;
            overflow: hidden;
        }

        .chat-header {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 15px 20px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-weight: bold;
            transition: background 0.3s;
        }

        .chat-header:hover {
            background: linear-gradient(135deg, #764ba2, #667eea);
        }

        .chat-body {
            background: white;
            max-height: 400px;
            display: flex;
            flex-direction: column;
            border: 1px solid #e0e0e0;
            border-top: none;
        }

        .chat-mensajes {
            height: 300px;
            overflow-y: auto;
            padding: 15px;
            background: #f9f9f9;
        }

        .mensaje-bienvenida {
            background: #e3f2fd;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 15px;
            border-left: 4px solid #2196f3;
            font-size: 0.95em;
        }

        .mensaje-bienvenida ul {
            margin: 10px 0 0 20px;
            color: #555;
        }

        .mensaje-usuario {
            background: #667eea;
            color: white;
            padding: 10px 15px;
            border-radius: 15px 15px 5px 15px;
            margin: 10px 0;
            max-width: 80%;
            float: right;
            clear: both;
        }

        .mensaje-asistente {
            background: white;
            padding: 10px 15px;
            border-radius: 15px 15px 15px 5px;
            margin: 10px 0;
            max-width: 80%;
            float: left;
            clear: both;
            border: 1px solid #e0e0e0;
        }

        .chat-input {
            display: flex;
            padding: 10px;
            background: white;
            border-top: 1px solid #e0e0e0;
        }

        .chat-input input {
            flex: 1;
            padding: 10px;
            border: 2px solid #e0e0e0;
            border-radius: 5px 0 0 5px;
            font-size: 14px;
        }

        .chat-input input:focus {
            outline: none;
            border-color: #667eea;
        }

        .chat-input button {
            padding: 10px 20px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            border-radius: 0 5px 5px 0;
            cursor: pointer;
            font-weight: bold;
        }

        .chat-input button:hover {
            background: linear-gradient(135deg, #764ba2, #667eea);
        }

        .loading-dots {
            display: inline-block;
        }

        .loading-dots:after {
            content: '.';
            animation: dots 1.5s steps(5, end) infinite;
        }

        @keyframes dots {
            0%, 20% { content: '.'; }
            40% { content: '..'; }
            60% { content: '...'; }
            80%, 100% { content: ''; }
        }
        </style>

        <script>
        function toggleChat() {
            const chatBody = document.getElementById('chatBody');
            const toggle = document.querySelector('.chat-toggle');
            if (chatBody.style.display === 'none') {
                chatBody.style.display = 'flex';
                toggle.textContent = '▲';
            } else {
                chatBody.style.display = 'none';
                toggle.textContent = '▼';
            }
        }

        async function enviarPregunta() {
            const input = document.getElementById('chatPregunta');
            const pregunta = input.value.trim();
            if (!pregunta) return;
            
            const mensajesDiv = document.getElementById('chatMensajes');
            mensajesDiv.innerHTML += `<div class="mensaje-usuario">${pregunta}</div>`;
            input.value = '';
            
            mensajesDiv.innerHTML += `<div class="mensaje-asistente" id="escribiendo">🤔 Pensando<span class="loading-dots"></span></div>`;
            mensajesDiv.scrollTop = mensajesDiv.scrollHeight;
            
            try {
                const response = await fetch('/api/asistente', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({pregunta})
                });
                
                const data = await response.json();
                document.getElementById('escribiendo').remove();
                
                if (data.respuesta) {
                    const respuestaFormateada = data.respuesta.replace(/\\n/g, '<br>');
                    mensajesDiv.innerHTML += `<div class="mensaje-asistente">${respuestaFormateada}</div>`;
                } else if (data.error) {
                    mensajesDiv.innerHTML += `<div class="mensaje-asistente" style="background: #ffebee; color: #c62828;">❌ Error: ${data.error}</div>`;
                }
                
                mensajesDiv.scrollTop = mensajesDiv.scrollHeight;
                
            } catch (error) {
                document.getElementById('escribiendo').remove();
                mensajesDiv.innerHTML += `<div class="mensaje-asistente" style="background: #ffebee; color: #c62828;">❌ Error de conexión</div>`;
            }
        }

        document.getElementById('chatPregunta').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                enviarPregunta();
            }
        });
        </script>
</body>
</html>
"""

# ============================================
# INICIALIZACIÓN DEL MOTOR
# ============================================
logger.info("🚀 Iniciando motor semántico...")

try:
    motor = MotorSparseOposiciones("vps_produccion")
    
    logger.info("🔌 Conectando a MySQL...")
    motor.conectar_mysql(
        host='localhost',
        user='oposiciones_user',
        password='Alameda2024Osuna??',
        database='opoujier'
    )
    
    logger.info("📂 Cargando caché...")
    if not motor.cargar_cache():
        logger.warning("⚠️ No hay caché, indexando...")
        motor.cargar_constitucion()
        motor.cargar_reglamento_congreso()
        motor.cargar_reglamento_senado()
        motor.cargar_ley_igualdad()
        motor.indexar()
        logger.info("✅ Indexación completada")
    else:
        logger.info(f"✅ Caché cargado: {len(motor.documentos)} documentos")

except Exception as e:
    logger.error(f"❌ Error al inicializar motor: {e}")
    traceback.print_exc()
    sys.exit(1)

logger.info("✅ Motor listo")

# ============================================
# RUTAS DE LA API
# ============================================

@app.route('/')
def home():
    return render_template_string(HTML_INTERFAZ)

@app.route('/api/estado')
def estado():
    try:
        return jsonify({
            'estado': 'ok',
            'documentos': len(motor.documentos) if motor else 0,
            'embeddings': str(motor.embeddings.shape) if motor.embeddings is not None else 'None'
        })
    except Exception as e:
        logger.error(f"Error en /api/estado: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/buscar', methods=['POST'])
def buscar():
    logger.info("="*50)
    logger.info("🔍 Petición a /api/buscar")
    
    try:
        data = request.json
        logger.debug(f"Datos recibidos: {data}")
        
        consulta = data.get('consulta', '')
        top_k = data.get('top_k', 10)
        ambitos = data.get('ambitos', ['todos'])
        
        if not consulta:
            logger.warning("Consulta vacía")
            return jsonify({'error': 'Consulta vacía'}), 400
        
        logger.info(f"📝 Consulta: '{consulta}', top_k: {top_k}, ambitos: {ambitos}")
        
        if motor is None:
            logger.error("Motor no inicializado")
            return jsonify({'error': 'Motor no inicializado'}), 500
        
        # Búsqueda con o sin filtros
        if 'todos' in ambitos:
            logger.info("🔧 Búsqueda normal (todos los documentos)")
            res = motor.buscar(consulta, top_k=top_k)
        else:
            logger.info(f"🔧 Búsqueda ESPECÍFICA en tipos: {ambitos}")
            if isinstance(ambitos, list) and len(ambitos) > 0:
                res = motor.buscar_por_tipo(consulta, ambitos, top_k=top_k)
            else:
                logger.warning(f"⚠️ ambitos mal formado: {ambitos}, usando búsqueda normal")
                res = motor.buscar(consulta, top_k=top_k)
        
        logger.info(f"   motor devolvió {len(res)} resultados")
        
        # Enriquecer resultados con sinopsis y concordancias
        resultados = []
        for r in res:
            meta = r['metadata']
            item = {
                'articulo': meta.get('articulo', ''),
                'titulo': meta.get('titulo', ''),
                'texto': meta.get('texto_corto', '')[:200] + ('...' if len(meta.get('texto_corto', '')) > 200 else ''),
                'texto_completo': meta.get('texto_corto', ''),
                'similitud': float(r['puntuacion']),
                'tipo': meta.get('tipo', ''),
                'tipo_abrev': {
                    'constitucion': 'CE',
                    'reglamento_congreso': 'RC',
                    'reglamento_senado': 'RS',
                    'ley_igualdad': 'LI'
                }.get(meta.get('tipo'), '')
            }
            
            # Si es Constitución, buscar sinopsis y concordancias
            if meta.get('tipo') == 'constitucion':
                try:
                    cursor = motor.conexion.cursor(dictionary=True)
                    cursor.execute("SELECT sinopsis, concordancias FROM opouj_sinopsis WHERE articulo = %s", (meta['articulo'],))
                    sinopsis_data = cursor.fetchone()
                    cursor.close()
                    
                    if sinopsis_data:
                        item['sinopsis'] = sinopsis_data['sinopsis'][:300] + '...' if len(sinopsis_data['sinopsis']) > 300 else sinopsis_data['sinopsis']
                        if sinopsis_data['concordancias']:
                            item['concordancias'] = [a.strip() for a in sinopsis_data['concordancias'].split(',')]
                except Exception as e:
                    logger.error(f"Error al buscar sinopsis: {e}")
            
            resultados.append(item)
        
        logger.info(f"   ✅ {len(resultados)} resultados formateados")
        
        return jsonify({
            'consulta': consulta,
            'resultados': resultados,
            'total': len(resultados)
        })
        
    except Exception as e:
        logger.error(f"❌ ERROR GENERAL: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route('/articulo/<tipo>/<num>')
def ver_articulo(tipo, num):
    """Muestra un artículo completo (para cuando se hace clic en una concordancia)"""
    try:
        for i, meta in enumerate(motor.metadata):
            if meta.get('articulo') == str(num) and meta.get('tipo') == tipo:
                texto_completo = motor.documentos[i]
                return f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Artículo {num}</title>
                    <style>
                        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
                        .container {{ background: white; border-radius: 10px; padding: 30px; box-shadow: 0 5px 15px rgba(0,0,0,0.1); }}
                        h1 {{ color: #667eea; margin-bottom: 10px; }}
                        h3 {{ color: #2c3e50; margin-bottom: 20px; }}
                        .texto {{ background: #f8f9fa; padding: 20px; border-radius: 10px; line-height: 1.8; }}
                        a {{ color: #667eea; text-decoration: none; }}
                        a:hover {{ text-decoration: underline; }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <h1>Artículo {num}</h1>
                        <h3>{meta.get('titulo', '')}</h3>
                        <div class="texto">{texto_completo}</div>
                        <p><a href="/">← Volver al buscador</a></p>
                    </div>
                </body>
                </html>
                """
        return "Artículo no encontrado", 404
    except Exception as e:
        logger.error(f"Error al mostrar artículo: {e}")
        return f"Error: {e}", 500
        
# Importar el asistente
from asistente_juridico import AsistenteJuridico

# Inicializar el asistente (solo una vez)
asistente_legal = AsistenteJuridico(modelo="mistral:7b")

@app.route('/api/asistente', methods=['POST'])
def consultar_asistente():
    """Endpoint para consultar al asistente jurídico"""
    try:
        data = request.json
        pregunta = data.get('pregunta', '').strip()
        
        if not pregunta:
            return jsonify({'error': 'La pregunta no puede estar vacía'}), 400
        
        print(f"🤔 Consulta al asistente: {pregunta[:50]}...")
        respuesta = asistente_legal.generar_respuesta(pregunta)
        
        return jsonify({'respuesta': respuesta})
        
    except Exception as e:
        print(f"❌ Error en asistente: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================
# PUNTO DE ENTRADA
# ============================================
if __name__ == '__main__':
    logger.info("="*50)
    logger.info("🌐 INICIANDO SERVIDOR WEB")
    logger.info("="*50)
    logger.info("📍 Accede desde tu navegador en:")
    logger.info("   http://185.237.253.17:5000")
    logger.info("="*50)
    
    puertos = [5000, 5001, 5002]
    for puerto in puertos:
        try:
            app.run(host='0.0.0.0', port=puerto, debug=False, threaded=True)
            break
        except OSError:
            logger.warning(f"Puerto {puerto} ocupado, probando siguiente...")
            continue