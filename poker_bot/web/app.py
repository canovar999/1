"""
PKR Money - Web Interface for Bankroll Management
"""

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import json


def create_app(poker_bot):
    """Создает Flask приложение"""
    app = Flask(__name__)
    CORS(app)
    
    # Ссылка на покерного бота
    app.poker_bot = poker_bot
    
    @app.route('/')
    def index():
        """Главная страница"""
        return render_template('index.html')
    
    @app.route('/api/game_state')
    def get_game_state():
        """API для получения состояния игры"""
        try:
            analysis = app.poker_bot.get_game_analysis()
            return jsonify({
                'success': True,
                'data': analysis
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/api/execute_action', methods=['POST'])
    def execute_action():
        """API для выполнения действия"""
        try:
            data = request.get_json()
            action = data.get('action')
            bet_size = data.get('bet_size', 0)
            
            # Используем реальный ActionExecutor
            from poker_bot.core.action_executor_clean import ActionExecutor
            executor = ActionExecutor()
            
            success = executor.execute_action(action, bet_size)
            
            return jsonify({
                'success': success,
                'message': f'Действие {action} {"выполнено" if success else "не выполнено"}'
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/api/settings', methods=['GET', 'POST'])
    def settings():
        """Настройки бота"""
        if request.method == 'GET':
            # Возвращаем текущие настройки
            return jsonify({
                'aggression_factor': app.poker_bot.strategy_engine.aggression_factor,
                'bluff_frequency': app.poker_bot.strategy_engine.bluff_frequency,
                'mode': app.poker_bot.mode
            })
        else:
            # Обновляем настройки
            data = request.get_json()
            
            if 'aggression_factor' in data:
                app.poker_bot.strategy_engine.aggression_factor = float(data['aggression_factor'])
            
            if 'bluff_frequency' in data:
                app.poker_bot.strategy_engine.bluff_frequency = float(data['bluff_frequency'])
            
            if 'mode' in data:
                app.poker_bot.mode = data['mode']
            
            return jsonify({'success': True, 'message': 'Настройки обновлены'})
    
    return app