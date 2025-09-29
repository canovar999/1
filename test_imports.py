#!/usr/bin/env python3
"""
Простой тест импортов для проверки структуры проекта
"""

def test_core_imports():
    """Тестирует импорты основных модулей"""
    try:
        from poker_bot.core import HandEvaluator, StrategyEngine, Action
        print("✅ Основные модули успешно импортированы")
        return True
    except ImportError as e:
        print(f"❌ Ошибка импорта основных модулей: {e}")
        return False

def test_vision_imports():
    """Тестирует импорты модулей компьютерного зрения"""
    try:
        from poker_bot.vision import ScreenCapture, GameParser, GameState
        print("✅ Модули компьютерного зрения успешно импортированы")
        return True
    except ImportError as e:
        print(f"❌ Ошибка импорта модулей CV: {e}")
        return False

def test_web_imports():
    """Тестирует импорты веб-модулей"""
    try:
        from poker_bot.web import create_app
        print("✅ Веб-модули успешно импортированы")
        return True
    except ImportError as e:
        print(f"❌ Ошибка импорта веб-модулей: {e}")
        return False

def test_basic_functionality():
    """Тестирует базовую функциональность"""
    try:
        from poker_bot.vision.image_processing import Card
        
        # Тестируем создание карт
        card1 = Card('A', 's')
        card2 = Card('K', 'h')
        
        assert str(card1) == 'A♠'
        assert str(card2) == 'K♥'
        assert card1.rank_value == 14
        assert card2.rank_value == 13
        
        print("✅ Базовая функциональность работает")
        return True
    except Exception as e:
        print(f"❌ Ошибка в базовой функциональности: {e}")
        return False

def main():
    """Главная функция тестирования"""
    print("Тестирование покерного бота...")
    print("=" * 40)
    
    tests = [
        test_core_imports,
        test_vision_imports,
        test_web_imports,
        test_basic_functionality
    ]
    
    results = []
    for test in tests:
        results.append(test())
    
    print("\n" + "=" * 40)
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"🎉 Все тесты пройдены! ({passed}/{total})")
        return 0
    else:
        print(f"⚠️  Некоторые тесты не пройдены: ({passed}/{total})")
        return 1

if __name__ == "__main__":
    import sys
    sys.exit(main())