#!/usr/bin/env python3
"""
PKR Money - Bankroll Manager and Analysis Tool
"""

import asyncio
import logging
import sys
import time
from threading import Thread

from poker_bot.core.strategy import StrategyEngine, Action
from poker_bot.vision.game_parser import GameParser
from poker_bot.vision.screen_capture import ScreenCapture


class PokerBot:
    """Основной класс покерного бота"""
    
    def __init__(self):
        self.game_parser = GameParser()
        self.strategy_engine = StrategyEngine()
        self.screen_capture = ScreenCapture()
        self.running = False
        self.mode = "manual"  # "auto" или "manual"
        
        # Настройка логирования
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('poker_bot.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def initialize(self) -> bool:
        """Инициализирует бота"""
        self.logger.info("Инициализация покерного бота...")
        
        # Инициализируем парсер игры
        if not self.game_parser.initialize():
            self.logger.error("Не удалось инициализировать парсер игры")
            return False
        
        self.logger.info("Бот успешно инициализирован")
        return True
    
    def start(self, mode: str = "manual"):
        """Запускает бота"""
        self.mode = mode
        self.running = True
        self.logger.info(f"Запуск бота в режиме: {mode}")
        
        if mode == "auto":
            self._run_auto_mode()
        else:
            self._run_manual_mode()
    
    def stop(self):
        """Останавливает бота"""
        self.running = False
        self.logger.info("Бот остановлен")
    
    def _run_auto_mode(self):
        """Автоматический режим"""
        self.logger.info("Запуск в автоматическом режиме")
        
        while self.running:
            try:
                # Парсим состояние игры
                game_state = self.game_parser.parse_game_state()
                
                if game_state.is_my_turn and game_state.available_actions:
                    # Принимаем решение
                    action, bet_size = self.strategy_engine.decide_action(game_state)
                    
                    # Выполняем действие
                    self._execute_action(action, bet_size)
                    
                    # Пауза после действия
                    time.sleep(2)
                
                # Пауза между циклами
                time.sleep(0.5)
                
            except KeyboardInterrupt:
                self.logger.info("Получен сигнал остановки")
                break
            except Exception as e:
                self.logger.error(f"Ошибка в автоматическом режиме: {e}")
                time.sleep(1)
    
    def _run_manual_mode(self):
        """Режим помощи в принятии решений"""
        self.logger.info("Запуск в режиме помощника")
        
        while self.running:
            try:
                # Парсим состояние игры
                game_state = self.game_parser.parse_game_state()
                
                if game_state.is_my_turn and game_state.available_actions:
                    # Получаем рекомендацию
                    action, bet_size = self.strategy_engine.decide_action(game_state)
                    
                    # Выводим рекомендацию
                    self._show_recommendation(game_state, action, bet_size)
                    
                    # Ждем решения игрока
                    user_input = input("Нажмите Enter для продолжения или 'q' для выхода: ")
                    if user_input.lower() == 'q':
                        break
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                self.logger.error(f"Ошибка в режиме помощника: {e}")
                time.sleep(1)
    
    def _execute_action(self, action: Action, bet_size: float):
        """Выполняет действие в игре"""
        self.logger.info(f"Выполнение действия: {action.value}, размер ставки: {bet_size}")
        
        try:
            if action == Action.FOLD:
                self.screen_capture.click_at_region('actions', offset=(0.2, 0.5))
            elif action == Action.CHECK:
                self.screen_capture.click_at_region('actions', offset=(0.5, 0.5))
            elif action == Action.CALL:
                self.screen_capture.click_at_region('actions', offset=(0.5, 0.5))
            elif action == Action.RAISE:
                # Сначала кликаем на кнопку рейза
                self.screen_capture.click_at_region('actions', offset=(0.8, 0.5))
                # Затем устанавливаем размер (зависит от интерфейса)
                # Здесь нужна дополнительная логика для ввода суммы
                time.sleep(0.5)
                # Подтверждаем ставку
                self.screen_capture.click_at_region('actions', offset=(0.8, 0.8))
            elif action == Action.ALL_IN:
                self.screen_capture.click_at_region('actions', offset=(0.9, 0.5))
            
            self.logger.info(f"Действие {action.value} выполнено")
            
        except Exception as e:
            self.logger.error(f"Ошибка при выполнении действия: {e}")
    
    def _show_recommendation(self, game_state, action: Action, bet_size: float):
        """Показывает рекомендацию игроку"""
        print("\n" + "="*50)
        print("РЕКОМЕНДАЦИЯ ПОКЕРНОГО БОТА")
        print("="*50)
        
        # Информация о руке
        if game_state.my_cards:
            cards_str = " ".join([str(card) for card in game_state.my_cards])
            print(f"Ваши карты: {cards_str}")
        
        if game_state.community_cards:
            community_str = " ".join([str(card) for card in game_state.community_cards])
            print(f"Общие карты: {community_str}")
        
        print(f"Улица: {game_state.street}")
        print(f"Банк: {game_state.pot_size}")
        print(f"Для колла: {game_state.current_bet_to_call}")
        print(f"Ваш стек: {game_state.my_stack}")
        
        # Рекомендация
        print(f"\n🎯 РЕКОМЕНДАЦИЯ: {action.value.upper()}")
        if bet_size > 0:
            print(f"💰 Размер ставки: {bet_size:.2f}")
        
        print("="*50)
    
    def get_game_analysis(self):
        """Возвращает анализ текущей игры для веб-интерфейса"""
        game_state = self.game_parser.parse_game_state()
        action, bet_size = self.strategy_engine.decide_action(game_state)
        
        return {
            'game_state': {
                'my_cards': [str(card) for card in game_state.my_cards],
                'community_cards': [str(card) for card in game_state.community_cards],
                'pot_size': game_state.pot_size,
                'my_stack': game_state.my_stack,
                'street': game_state.street,
                'is_my_turn': game_state.is_my_turn,
                'available_actions': game_state.available_actions
            },
            'recommendation': {
                'action': action.value,
                'bet_size': bet_size,
                'confidence': 0.8  # Заглушка для уровня уверенности
            }
        }


def main():
    """Главная функция"""
    print("PKR Money - Bankroll Manager v1.0")
    print("=" * 40)
    
    bot = PokerBot()
    
    # Инициализация
    if not bot.initialize():
        print("Ошибка инициализации. Завершение работы.")
        return
    
    # Выбор режима
    print("\nВыберите режим работы:")
    print("1. Автоматический режим (бот играет сам)")
    print("2. Режим помощника (рекомендации)")
    print("3. Веб-интерфейс")
    
    try:
        choice = input("Ваш выбор (1-3): ").strip()
        
        if choice == "1":
            print("\n⚠️  ВНИМАНИЕ: Убедитесь, что использование бота разрешено!")
            confirm = input("Продолжить в автоматическом режиме? (y/N): ").strip().lower()
            if confirm == 'y':
                bot.start("auto")
            else:
                print("Отменено пользователем")
        
        elif choice == "2":
            bot.start("manual")
        
        elif choice == "3":
            print("Запуск веб-интерфейса...")
            from poker_bot.web.app import create_app
            app = create_app(bot)
            print("Откройте http://localhost:5000 в браузере")
            app.run(host='0.0.0.0', port=5000, debug=False)
        
        else:
            print("Неверный выбор")
    
    except KeyboardInterrupt:
        print("\nЗавершение работы...")
    except Exception as e:
        print(f"Ошибка: {e}")
    finally:
        bot.stop()


if __name__ == "__main__":
    main()