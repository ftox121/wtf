from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Sum
from datetime import datetime, timedelta
from .models import Subscription, Category, PaymentHistory
from .ml_predictor import SubscriptionPredictor
import json

@login_required
def dashboard(request):
    subs = Subscription.objects.filter(user=request.user, is_active=True)
    
    total_monthly = sum(s.amount if s.frequency == 'monthly' else 
                       s.amount * 4 if s.frequency == 'weekly' else
                       s.amount / 12 if s.frequency == 'yearly' else
                       s.amount for s in subs)
    
    total_yearly = sum(s.get_yearly_cost() for s in subs)
    
    upcoming = subs.filter(next_payment__lte=datetime.now().date() + timedelta(days=7))
    
    categories_data = {}
    for sub in subs:
        cat_name = sub.category.name if sub.category else "Без категории"
        if cat_name not in categories_data:
            categories_data[cat_name] = {'count': 0, 'total': 0}
        categories_data[cat_name]['count'] += 1
        categories_data[cat_name]['total'] += float(sub.amount)
    
    # ML прогнозирование
    predictor = SubscriptionPredictor()
    prediction = predictor.predict_next_month(list(subs))
    
    context = {
        'subscriptions': subs,
        'total_monthly': total_monthly,
        'total_yearly': total_yearly,
        'active_count': subs.count(),
        'upcoming_payments': upcoming,
        'categories_data': categories_data,
        'ml_prediction': prediction,
    }
    return render(request, 'dashboard.html', context)

@login_required
def analytics(request):
    """Страница аналитики с ML прогнозами"""
    subs = Subscription.objects.filter(user=request.user)
    active_subs = subs.filter(is_active=True)
    
    predictor = SubscriptionPredictor()
    
    # Прогноз на следующий месяц
    prediction = predictor.predict_next_month(list(active_subs))
    
    # Выявление аномалий
    anomalies = predictor.detect_anomalies(list(active_subs))
    
    # Предложения по оптимизации
    suggestions = predictor.suggest_optimizations(list(active_subs))
    
    # История расходов по месяцам (последние 6 месяцев)
    monthly_stats = []
    for i in range(6):
        date = datetime.now().date() - timedelta(days=30*i)
        month_subs = active_subs.filter(start_date__lte=date)
        total = sum(predictor.get_monthly_cost(s) for s in month_subs)
        monthly_stats.append({
            'month': date.strftime('%B %Y'),
            'total': float(total)
        })
    monthly_stats.reverse()
    
    context = {
        'prediction': prediction,
        'anomalies': anomalies,
        'suggestions': suggestions,
        'monthly_stats': monthly_stats,
        'monthly_stats_json': json.dumps(monthly_stats),
    }
    
    return render(request, 'analytics.html', context)

@login_required
def add_subscription(request):
    if request.method == 'POST':
        sub = Subscription(
            user=request.user,
            name=request.POST['name'],
            amount=request.POST['amount'],
            currency=request.POST.get('currency', 'RUB'),
            frequency=request.POST['frequency'],
            start_date=request.POST['start_date'],
            next_payment=request.POST['next_payment'],
            description=request.POST.get('description', ''),
        )
        cat_id = request.POST.get('category')
        if cat_id:
            sub.category = Category.objects.get(id=cat_id)
        sub.save()
        return redirect('dashboard')
    
    categories = Category.objects.all()
    return render(request, 'add_subscription.html', {'categories': categories})

@login_required
def edit_subscription(request, pk):
    sub = get_object_or_404(Subscription, pk=pk, user=request.user)
    if request.method == 'POST':
        sub.name = request.POST['name']
        sub.amount = request.POST['amount']
        sub.currency = request.POST.get('currency', 'RUB')
        sub.frequency = request.POST['frequency']
        sub.start_date = request.POST['start_date']
        sub.next_payment = request.POST['next_payment']
        sub.description = request.POST.get('description', '')
        cat_id = request.POST.get('category')
        if cat_id:
            sub.category = Category.objects.get(id=cat_id)
        sub.save()
        return redirect('dashboard')
    
    categories = Category.objects.all()
    return render(request, 'edit_subscription.html', {'subscription': sub, 'categories': categories})

@login_required
def delete_subscription(request, pk):
    sub = get_object_or_404(Subscription, pk=pk, user=request.user)
    if request.method == 'POST':
        sub.delete()
        return redirect('dashboard')
    return render(request, 'delete_confirm.html', {'subscription': sub})

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})

@login_required
def logout_view(request):
    """Страница подтверждения выхода"""
    if request.method == 'POST':
        from django.contrib.auth import logout
        logout(request)
        return redirect('login')
    return render(request, 'logout_confirm.html')