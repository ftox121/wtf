import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.preprocessing import MinMaxScaler
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

class SubscriptionPredictor:
    """ML модель для прогнозирования расходов на подписки"""
    
    def __init__(self):
        self.model = None
        self.scaler = MinMaxScaler()
        
    def prepare_data(self, subscriptions):
        """Подготовка данных для обучения"""
        if not subscriptions:
            return None, None
        
        data = []
        for sub in subscriptions:
            # Преобразуем периодичность в месячную стоимость
            freq_multiplier = {
                'daily': 30,
                'weekly': 4,
                'monthly': 1,
                'quarterly': 1/3,
                'yearly': 1/12,
            }
            monthly_cost = float(sub.amount) * freq_multiplier.get(sub.frequency, 1)
            
            # Дни с момента создания
            days_active = (datetime.now().date() - sub.start_date).days
            
            data.append({
                'monthly_cost': monthly_cost,
                'days_active': days_active,
                'is_active': 1 if sub.is_active else 0,
                'category': hash(sub.category.name) % 100 if sub.category else 0,
            })
        
        df = pd.DataFrame(data)
        return df
    
    def build_model(self, input_shape):
        """Создание нейронной сети"""
        model = keras.Sequential([
            layers.Dense(64, activation='relu', input_shape=(input_shape,)),
            layers.Dropout(0.2),
            layers.Dense(32, activation='relu'),
            layers.Dropout(0.2),
            layers.Dense(16, activation='relu'),
            layers.Dense(1)
        ])
        
        model.compile(
            optimizer='adam',
            loss='mse',
            metrics=['mae']
        )
        
        return model
    
    def predict_next_month(self, subscriptions):
        """Прогнозирование расходов на следующий месяц"""
        df = self.prepare_data(subscriptions)
        
        if df is None or len(df) < 3:
            # Если данных мало, возвращаем простую сумму
            total = sum(self.get_monthly_cost(sub) for sub in subscriptions if sub.is_active)
            return {
                'prediction': float(total),
                'confidence': 'low',
                'trend': 'stable',
                'recommendation': 'Недостаточно данных для ML прогноза. Добавьте больше подписок.'
            }
        
        # Простое прогнозирование на основе статистики
        monthly_costs = df['monthly_cost'].values
        mean_cost = np.mean(monthly_costs)
        std_cost = np.std(monthly_costs)
        trend = self.calculate_trend(monthly_costs)
        
        # Прогноз с учетом тренда
        prediction = mean_cost * (1 + trend)
        
        confidence = 'high' if std_cost / mean_cost < 0.3 else 'medium' if std_cost / mean_cost < 0.5 else 'low'
        
        trend_text = 'рост' if trend > 0.05 else 'снижение' if trend < -0.05 else 'стабильность'
        
        recommendation = self.generate_recommendation(prediction, mean_cost, trend)
        
        return {
            'prediction': float(prediction),
            'current_average': float(mean_cost),
            'confidence': confidence,
            'trend': trend_text,
            'trend_percent': float(trend * 100),
            'recommendation': recommendation
        }
    
    def get_monthly_cost(self, sub):
        """Получить месячную стоимость подписки"""
        freq_map = {
            'daily': 30,
            'weekly': 4,
            'monthly': 1,
            'quarterly': 1/3,
            'yearly': 1/12,
        }
        return float(sub.amount) * freq_map.get(sub.frequency, 1)
    
    def calculate_trend(self, data):
        """Расчет тренда"""
        if len(data) < 2:
            return 0
        
        # Простая линейная регрессия
        x = np.arange(len(data))
        y = data
        
        # Коэффициент наклона
        slope = np.polyfit(x, y, 1)[0]
        mean_y = np.mean(y)
        
        return slope / mean_y if mean_y != 0 else 0
    
    def generate_recommendation(self, prediction, current, trend):
        """Генерация рекомендаций"""
        diff_percent = ((prediction - current) / current * 100) if current > 0 else 0
        
        if trend > 0.1:
            return f"⚠️ Ваши расходы растут на {abs(diff_percent):.1f}%. Рассмотрите возможность отказа от неиспользуемых подписок."
        elif trend < -0.1:
            return f"✅ Отлично! Ваши расходы снижаются на {abs(diff_percent):.1f}%."
        else:
            return "📊 Ваши расходы стабильны. Продолжайте контролировать подписки."
    
    def detect_anomalies(self, subscriptions):
        """Выявление аномальных подписок"""
        df = self.prepare_data(subscriptions)
        
        if df is None or len(df) < 3:
            return []
        
        monthly_costs = df['monthly_cost'].values
        mean_cost = np.mean(monthly_costs)
        std_cost = np.std(monthly_costs)
        
        anomalies = []
        
        for i, sub in enumerate(subscriptions):
            cost = self.get_monthly_cost(sub)
            z_score = (cost - mean_cost) / std_cost if std_cost > 0 else 0
            
            if abs(z_score) > 2:  # Отклонение больше 2 сигм
                anomalies.append({
                    'subscription': sub,
                    'monthly_cost': cost,
                    'z_score': z_score,
                    'reason': 'Необычно дорогая' if z_score > 0 else 'Необычно дешевая'
                })
        
        return anomalies
    
    def suggest_optimizations(self, subscriptions):
        """Предложения по оптимизации"""
        suggestions = []
        
        # Группируем по категориям
        category_subs = {}
        for sub in subscriptions:
            if not sub.is_active:
                continue
                
            cat_name = sub.category.name if sub.category else "Без категории"
            if cat_name not in category_subs:
                category_subs[cat_name] = []
            category_subs[cat_name].append(sub)
        
        # Ищем дубликаты в категориях
        for cat, subs in category_subs.items():
            if len(subs) > 1:
                total_cost = sum(self.get_monthly_cost(s) for s in subs)
                suggestions.append({
                    'type': 'duplicate',
                    'category': cat,
                    'count': len(subs),
                    'total_cost': total_cost,
                    'message': f"У вас {len(subs)} подписок в категории '{cat}'. Возможно, некоторые дублируются?"
                })
        
        # Ищем неактивные старые подписки
        for sub in subscriptions:
            if sub.is_active:
                days_active = (datetime.now().date() - sub.start_date).days
                if days_active > 365:  # Больше года
                    suggestions.append({
                        'type': 'old',
                        'subscription': sub,
                        'days_active': days_active,
                        'message': f"Подписка '{sub.name}' активна {days_active} дней. Вы всё ещё ей пользуетесь?"
                    })
        
        return suggestions
