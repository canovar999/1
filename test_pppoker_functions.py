#!/usr/bin/env python3
"""
Тест новых функций для PPPoker
"""

def test_pppoker_processor():
    """Тестирует PPPokerImageProcessor"""
    try:
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor, Card
        
        processor = PPPokerImageProcessor()
        
        # Тестируем создание карты
        card = Card('A', 's')
        assert str(card) == 'A♠'
        
        print("✅ PPPokerImageProcessor импортируется и работает")
        return True
    except Exception as e:
        print(f"❌ Ошибка PPPokerImageProcessor: {e}")
        return False

def test_action_executor():
    """Тестирует ActionExecutor"""
    try:
        from poker_bot.core.action_executor_clean import ActionExecutor
        
        executor = ActionExecutor()
        
        # Тестируем создание (без выполнения действий)
        history = executor.get_action_history()
        assert isinstance(history, list)
        
        print("✅ ActionExecutor импортируется и работает")
        return True
    except Exception as e:
        print(f"❌ Ошибка ActionExecutor: {e}")
        return False

def test_web_api():
    """Тестирует веб-интерфейс"""
    try:
        from poker_bot.web import create_app
        
        # Создаем фиктивного бота для теста
        class MockBot:
            def __init__(self):
                from poker_bot.core.strategy import StrategyEngine
                self.strategy_engine = StrategyEngine()
                self.mode = 'manual'
            
            def get_game_analysis(self):
                return {'status': 'test'}
        
        mock_bot = MockBot()
        app = create_app(mock_bot)
        
        assert app is not None
        
        print("✅ Веб-интерфейс создается успешно")
        return True
    except Exception as e:
        print(f"❌ Ошибка веб-интерфейса: {e}")
        return False

def test_pppoker_integration():
    """Тест интеграции PPPoker функций"""
    try:
        # Проверяем, что все модули могут работать вместе
        from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
        from poker_bot.core.action_executor_clean import ActionExecutor
        
        processor = PPPokerImageProcessor()
        executor = ActionExecutor()
        
        # Тест без реального окна PPPoker
        result = executor.test_button_detection()
        
        # Ожидаем либо успешный результат, либо ошибку "window not found"
        assert isinstance(result, dict)
        
        print("✅ Интеграция PPPoker функций работает")
        return True
    except Exception as e:
        print(f"❌ Ошибка интеграции: {e}")
        return False

def main():
    """Главная функция тестирования"""
    print("Тестирование новых функций PPPoker...")
    print("=" * 50)
    
    tests = [
        test_pppoker_processor,
        test_action_executor, 
        test_web_api,
        test_pppoker_integration
    ]
    
    results = []
    for test in tests:
        results.append(test())
    
    print("\n" + "=" * 50)
    passed = sum(results)
    total = len(results)
    
    print(f"📊 ИТОГИ: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("🎉 ВСЕ НОВЫЕ ФУНКЦИИ РАБОТАЮТ!")
        return 0
    else:
        print("⚠️  Есть проблемы с некоторыми функциями")
        return 1

if __name__ == "__main__":
    import sys
    sys.exit(main())