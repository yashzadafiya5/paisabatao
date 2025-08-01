from django.shortcuts import render, redirect
from django.http import JsonResponse
from .models import Expense, UserProfile
import json
import re
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Q
from django.template.loader import render_to_string
from datetime import datetime, timedelta
from django.views.decorators.cache import never_cache
# --- Keywords for Voice/Text Parsing ---
CREDIT_KEYWORDS = [
    "credit", "received", "income", "salary", "bonus", "refund", "won", "transferred", "got", "deposit",
    "cashback", "reimbursed", "earned", "commission", "interest", "gifted", "added", "top-up", "payment received",
    "loan received", "dividend", "credited", "funded", "paid to me", "received from", "remitted", "gift received",
    "advance received", "incoming", "transfer from", "payment in", "settled", 'earn', 'earned', 'income',
    "मिला", "आया", "पैसे मिले", "जमा", "क्रेडिट", "वापस मिला", "लाभ", "वेतन", "सैलरी", "इनकम", "रिफंड",
    "कमाई", "बोनस", "पुरस्कार", "मिल गया", "भेजा", "ट्रांसफर किया", "जमा हुआ", "क्रेडिट हुआ", "पेमेंट मिला",
    "उधार मिला", "राशि आई", "डिपॉजिट", "पैसे डाले", "मिलने वाला", "धन मिला", "ब्याज मिला", 'लिए',
    "મળ્યું", "આવક", "ક્રેડિટ", "પછી મળ્યું", "મળ્યા", "જમા", "લાભ", "સેલેરી", "પગાર", "ઇન્કમ",
    "પાછું મળ્યું", "રીફંડ", "ઉપાર્જન", "હિસ્સો મળ્યો", "ગિફ્ટ મળ્યું", "ટ્રાન્સફર", "મારું હતું", "ભીંજાયું", 'કમાયું', 'કમાણો',
    "હિસાબ મળ્યો", "મનજર", "માફ કરી દીધું", "મટકી આવી", "ઉમેરો", "જમાવટ", "મને મળ્યું", "જમાવાયું", 'મળી', 'મળ્યું',
    "ડિપોઝિટ", "ટોપઅપ", "તાબે મળ્યું", "મટકીથી મળ્યું", "વાપસી", "ઇનકમ", "આવતી રકમ", "ભંડોળ", "જમાવ્યું",'લીધા'
]

DEBIT_KEYWORDS = [
    "debit", "spent", "paid", "gave", "transferred", "bought", "purchase", "expense", "loan given",
    "deducted", "bill paid", "paid for", "payment made", "charged", "amount paid", "sent", "withdrew",
    "cash withdrawn", "loaned", "invested", "shopping", "fuel", "emi", "rent paid", "money spent", "ordered", 'burn',
    "खर्च", "दिया", "भेजा", "जमा किया", "पेमेंट किया", "भुगतान", "खरीदा", "निकाला", "उधार दिया",
    "बिल जमा किया", "भुगतान किया", "जमा करवाया", "भेज दिए", "भेज दी", "ट्रांसफर किया", "ईएमआई",
    "खरीदारी", "ईंधन", "रेंट दिया", "निकासी", "काटा", "नकद निकाला", "दिया गया", "चुकाया", "ऑर्डर किया",
    "निवेश किया",
    "ખર્ચ", "આપ્યું", "પૈસા આપ્યા", "ટ્રાન્સફર કર્યું", "ખરીદ્યું", "દિલું", "દેવામાં", "પેમેન્ટ કર્યું",
    "નાણાં ચૂકવ્યાં", "ઉધાર આપ્યું", "ભંડોળ આપ્યું", "બીલ ભર્યું", "આપવાની રકમ", "પેડ", "દિલી", "ગઈ",
    "ઊઠાવી", "ઓર્ડર કર્યું", "મંગાવ્યું", "પસંદ કર્યું", "બિલ ભર્યું", "વીમો આપ્યો", "હપ્તો", "ઈએમઆઈ",
    "નિક્ષેપ", "ચુકવણી", "દાણ આપ્યું", "વીમો ભર્યો", "વપરાયું", "કાપાયું", "ઊપાડી", "શોપિંગ", "પેમેન્ટ", "મોંઘવારી"
]

CATEGORY_KEYWORDS = {
    'Food': ['food', 'खाना', 'ભોજન', 'coffee', 'chai', 'dinner', 'lunch', 'breakfast', 'grocery'],
    'Rent': ['rent', 'किराया', 'ભાડું', 'house', 'home', 'flat'],
    'Travel': ['travel', 'यात्रा', 'મુસાફરી', 'bus', 'train', 'flight', 'petrol', 'fuel', 'taxi', 'auto'],
    'Shopping': ['shopping', 'खरीदारी', 'ખરીદી', 'clothes', 'shoes', 'fashion', 'market'],
    'Bills': ['bills', 'बिल', 'બિલ', 'electricity', 'water', 'internet', 'mobile'],
    'Health': ['health', 'स्वास्थ्य', 'આરોગ્ય', 'doctor', 'medicine', 'hospital', 'clinic'],
    'Education': ['education', 'शिक्षा', 'શિક્ષણ', 'school', 'college', 'fees', 'books'],
    'Entertainment': ['entertainment', 'मनोरंजन', 'મનોરંજન', 'movie', 'party', 'fun', 'game'],
    'Other': ['other', 'अन्य', 'અન્ય', 'miscellaneous']
}

MODE_KEYWORDS = {
    'Cash': ['cash', 'नकद', 'રોકડ'],
    'UPI': ['upi', 'paytm', 'gpay', 'phonepe', 'bhim'],
    'Card': ['card', 'debit card', 'credit card'],
    'Wallet': ['wallet', 'purse'],
    'Bank Transfer': ['bank transfer', 'neft', 'rtgs', 'imps']
}

TIME_KEYWORDS = {
    'this month': ['this month', 'इस महीने', 'इस माह', 'આ મહિનો', 'આ મહિને'],
    'last month': ['last month', 'पिछले महीने', 'गए महीने', 'पिछला महीना', 'પાછલા મહિને'],
    'this week': ['this week', 'इस हफ्ते', 'आठवडी', 'આ અઠવાડિયે'],
    'last week': ['last week', 'पिछले हफ्ते', 'ગયા અઠવાડિયે'],
    'today': ['today', 'आज', 'આજ'],
    'yesterday': ['yesterday', 'कल', 'કાલે']
}

def contains_keyword(text, keywords):
    text = text.lower()
    return any(word.lower() in text for word in keywords)

def detect_type(transcript):
    if contains_keyword(transcript, CREDIT_KEYWORDS):
        return 'Credit'
    elif contains_keyword(transcript, DEBIT_KEYWORDS):
        return 'Debit'
    return 'Debit' # Default to Debit if neither is strongly detected

def detect_category(transcript):
    for cat_name, keywords in CATEGORY_KEYWORDS.items():
        if contains_keyword(transcript, keywords):
            return cat_name
    return 'Other'

def detect_mode(transcript):
    for mode_name, keywords in MODE_KEYWORDS.items():
        if contains_keyword(transcript, keywords):
            return mode_name
    return 'Cash'

def parse_amount(transcript):
    amount_match = re.search(r'(\d+(\.\d{1,2})?)', transcript)
    if amount_match:
        return float(amount_match.group(1))
    return 0.0

def get_date_range_from_command(command):
    start_date = None
    end_date = None
    now = timezone.now()

    if contains_keyword(command, TIME_KEYWORDS['this month']):
        start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_date = (now.replace(day=28) + timedelta(days=4)).replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    elif contains_keyword(command, TIME_KEYWORDS['last month']):
        end_of_last_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
        start_date = end_of_last_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_date = end_of_last_month
    elif contains_keyword(command, TIME_KEYWORDS['this week']):
        start_date = now - timedelta(days=now.weekday()) # Monday of this week
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=6) # Sunday of this week
        end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
    elif contains_keyword(command, TIME_KEYWORDS['last week']):
        start_date = now - timedelta(days=now.weekday() + 7) # Monday of last week
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=6) # Sunday of last week
        end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
    elif contains_keyword(command, TIME_KEYWORDS['today']):
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    elif contains_keyword(command, TIME_KEYWORDS['yesterday']):
        yesterday = now - timedelta(days=1)
        start_date = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)

    return start_date, end_date

@login_required
def home(request):
    # Handle manual POST submission
    if request.method == "POST":
        try:
            amount = float(request.POST.get('amount'))
            expense_type = request.POST.get('type')
            category = request.POST.get('category')
            payment_mode = request.POST.get('payment_mode')
            description = request.POST.get('description', '')

            Expense.objects.create(
                user=request.user,
                amount=amount,
                type=expense_type,
                category=category,
                payment_mode=payment_mode,
                description=description,
            )
            messages.success(request, "✅ Transaction added successfully!")
            return redirect('home')

        except Exception as e:
            messages.error(request, f"❌ Error adding transaction: {str(e)}")

    # Data for the index/home page (e.g., quick add categories)
    category_shortcuts = [
        {'name': 'Food', 'icon': 'utensils', 'mode': 'Cash'},
        {'name': 'Rent', 'icon': 'home', 'mode': 'UPI'},
        {'name': 'Travel', 'icon': 'plane', 'mode': 'Card'},
        {'name': 'Shopping', 'icon': 'shopping-cart', 'mode': 'Wallet'},
        {'name': 'Health', 'icon': 'heartbeat', 'mode': 'Cash'},
        {'name': 'Bills', 'icon': 'receipt', 'mode': 'Bank Transfer'},
        {'name': 'Education', 'icon': 'book', 'mode': 'Online'},
        {'name': 'Entertainment', 'icon': 'film', 'mode': 'UPI'},
        {'name': 'Other', 'icon': 'ellipsis-h', 'mode': 'Other'},
    ]

    return render(request, 'index.html', {
        'category_shortcuts': category_shortcuts,
    })

@csrf_exempt
@login_required
def voice_transcribe_api(request):
    if request.method != "POST":
        return JsonResponse({'message': 'Invalid request method'}, status=405)

    data = json.loads(request.body)
    transcript = data.get('transcript', '').lower()

    amount = parse_amount(transcript)
    if amount == 0:
        return JsonResponse({'message': 'Amount not found in your command. Please specify the amount (e.g., "Debit ₹150 for chai").'}, status=400)

    expense_type = detect_type(transcript)
    category = detect_category(transcript)
    payment_mode = detect_mode(transcript)
    
    # Extracting description more intelligently
    description = transcript
    for key_list in [CREDIT_KEYWORDS, DEBIT_KEYWORDS, CATEGORY_KEYWORDS.values(), MODE_KEYWORDS.values()]:
        for keyword in [item for sublist in key_list for item in sublist]:
            description = description.replace(keyword, '')
    
    # description = re.sub(r'\d+(\.\d{1,2})?', '', description) # Remove amount
    # description = description.replace('for', '').replace('notes', '').replace('note', '').strip()
    # description = description if description else f"{expense_type} for {category}"
    # description = description.capitalize()


    try:
        Expense.objects.create(
            user=request.user,
            amount=amount,
            type=expense_type,
            category=category,
            payment_mode=payment_mode,
            description=transcript
        )
        message = f'✅ {expense_type} of ₹{amount:.2f} saved for {category} via {payment_mode}.'
        return JsonResponse({'message': message, 'success': True})
    except Exception as e:
        message = f"❌ Error saving expense: {str(e)}"
        return JsonResponse({'message': message, 'success': False}, status=500)

from django.db.models import Sum
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from collections import defaultdict

@login_required
def dashboard(request):
    user = request.user
    user_profile, created = UserProfile.objects.get_or_create(user=user)

    today = date.today()
    current_month_start = today.replace(day=1)
    current_month_end = current_month_start + relativedelta(months=1) - timedelta(days=1)


    # Monthly Totals
    now = timezone.now()
    monthly_total_debit = Expense.objects.filter(
        user=user,
        type='Debit',
        created_at__month=now.month,
        created_at__year=now.year
    ).aggregate(Sum('amount'))['amount__sum'] or 0

    monthly_total_credit = Expense.objects.filter(
        user=user,
        type='Credit',
        created_at__month=now.month,
        created_at__year=now.year
    ).aggregate(Sum('amount'))['amount__sum'] or 0
    
    monthly_balance = monthly_total_credit - monthly_total_debit

    # Default transactions for the table (can be filtered by AJAX)
    expenses = Expense.objects.filter(user=user).order_by('-created_at')[:10]

    # Smart Advice Logic
    # Using profile's income and age for personalized advice
    income = user_profile.monthly_income
    age = user_profile.age()

    category_advice = []
    if income > 0 and age is not None:
        # Base allocations (adjust as needed for your "smart" logic)
        allocations = {
            'Food': 0.25, 'Rent': 0.30, 'Travel': 0.10,
            'Shopping': 0.10, 'Health': 0.10, 'Entertainment': 0.05,
            'Bills': 0.05, 'Education': 0.05, 'Other': 0.05
        }

        # Age-based adjustments (example logic)
        if age < 25:
            allocations['Entertainment'] += 0.03
            allocations['Shopping'] += 0.02
            allocations['Health'] -= 0.05 # Assuming less health spending for young
        elif age > 45:
            allocations['Health'] += 0.05
            allocations['Entertainment'] -= 0.03
            allocations['Shopping'] -= 0.02

        for category_name in CATEGORY_KEYWORDS.keys(): # Iterate through all defined categories
            spent = Expense.objects.filter(
                user=user,
                type='Debit',
                category=category_name,
                created_at__month=now.month,
                created_at__year=now.year
            ).aggregate(Sum('amount'))['amount__sum'] or 0

            ideal = income * allocations.get(category_name, 0) # Get allocated percentage
            
            status = "✅ On Track"
            if ideal > 0: # Avoid division by zero
                if spent > ideal * 1.1: # 10% over budget
                    status = "🔴 Over Budget"
                elif spent < ideal * 0.5: # Less than 50% of ideal
                    status = "🟡 Underutilized"

            category_advice.append({
                'category': category_name,
                'spent': spent,
                'ideal': round(ideal, 2), # Round for display
                'status': status,
            })
    else:
        messages.warning(request, "Please update your **Monthly Income** and **Birthdate** in your profile to get personalized spending advice!")

    monthly_debit_transactions = Expense.objects.filter(
        user=user,
        type='Debit',
        created_at__date__gte=current_month_start,
        created_at__date__lte=current_month_end
    ).values('category').annotate(total_spent=Sum('amount'))

    category_data = []
    for item in monthly_debit_transactions:
        category_data.append({
            'category': item['category'],
            'amount': float(item['total_spent']) # Ensure it's a float for JS
        })

    # --- Data for Monthly Spending Trend (e.g., last 6 months) ---
    spending_trend_labels = []
    spending_trend_data = []
    for i in range(5, -1, -1): # Last 6 months including current
        month_start = today.replace(day=1) - relativedelta(months=i)
        month_end = month_start + relativedelta(months=1) - timedelta(days=1)

        total_spent_in_month = Expense.objects.filter(
            user=user,
            type='Debit',
            created_at__date__gte=month_start,
            created_at__date__lte=month_end
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        spending_trend_labels.append(month_start.strftime('%b %Y')) # e.g., "Jan 2024"
        spending_trend_data.append(float(total_spent_in_month))
    return render(request, 'dashboard.html', {
        'monthly_total_debit': monthly_total_debit,
        'monthly_total_credit': monthly_total_credit,
        'monthly_balance': monthly_balance,
        'expenses': expenses, # Initial display for the table
        'category_advice': category_advice,
        'current_date': now,
        'category_keywords': CATEGORY_KEYWORDS, # Pass keywords for JS filtering
        'mode_keywords': MODE_KEYWORDS, # Pass payment modes for JS filtering
    })

@csrf_exempt
@never_cache
@login_required
def filter_expenses_api(request):
    if request.method == "GET":
        category = request.GET.get('category')
        mode = request.GET.get('mode')
        type_ = request.GET.get('type')
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        filters = {'user': request.user}
        if category:
            filters['category'] = category
        if mode:
            filters['payment_mode'] = mode
        if type_:
            filters['type'] = type_
        
        # Parse dates safely
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                filters['created_at__date__gte'] = start_date
            except ValueError:
                pass # Ignore invalid date
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                filters['created_at__date__lte'] = end_date
            except ValueError:
                pass # Ignore invalid date

        expenses = Expense.objects.filter(**filters).order_by('-created_at')
        total_amount = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

        print(expenses)
        html = render_to_string('partials/_expense_table.html', {
            'expenses': expenses # Use 'expenses' as the variable name for consistency
        }, request=request) # Pass request to render_to_string if context processors are used

        message = f"📊 Filtered results. Total: ₹{total_amount:.2f}"
        return JsonResponse({'html': html, 'message': message, 'total_amount': float(total_amount)})
    return JsonResponse({'error': 'Invalid method'}, status=405)

@csrf_exempt
@login_required
def voice_dashboard_api(request):
    if request.method != "POST":
        return JsonResponse({'message': 'Invalid request method'}, status=405)

    data = json.loads(request.body)
    transcript = data.get('transcript', '').lower()

    keywords = transcript.split()

    filters = {'user': request.user}
    message_prefix = "📊 "
    total_type_label = "Total" # Default for combined or unspecified

    # Detect date range from command
    start_date, end_date = get_date_range_from_command(transcript)
    if start_date:
        filters['created_at__gte'] = start_date
    if end_date:
        filters['created_at__lte'] = end_date
    
    # Detect total/summary query
    is_total_query = False
    if any(k in transcript for k in [
        "total", "summary", "overall", "report", "kitna", "how much", "कितना", "कुल", "ટોટલ", "કેટલો",
        "खर्च", "खर्चा", "income", "earned", "कमाई", "आय", "salary", "मिला", "मिला", "મળ્યું", "આવક", "જમા", "કમાણી", "કમાયું", "કેટલા",
        "કેટલા પૈસા", "કેટલા ખર્ચ", "કેટલા ખર્ચા", "કેટલા પૈસા મળ્યા", "કેટલા કમાયા", "કેટલા કમાણી", "કેટલા કમાણી",
        'टोटल','कुल', 'कुल मिलाकर', 'कुल खर्च', 'कुल कमाई', 'कुल आय', 'कुल वेतन', 'कुल पैसे',
        'कुल राशि', 'कुल रकम', 'कुल खर्चा', 'कुल खर्चे', 'कुल कमाई हुई', 'कुल कमाई गई', 'कुल कमाई हुई थी',
    ]):
        is_total_query = True

    # Detect specific type (Debit/Credit) for total
    if contains_keyword(transcript, ["income", "कमाई", "salary", "आय", "received", "જમ્મો", "કમાણી", "મળ્યું", "આવક"]):
        filters['type'] = 'Credit'
        total_type_label = "Income"
    elif contains_keyword(transcript, ["expense", "खर्च", "खर्चा", "डेबिट", "ખર્ચો", "spent", "paid"]):
        filters['type'] = 'Debit'
        total_type_label = "Expense"

    # Additional filtering from voice command
    category_from_command = detect_category(transcript)
    if category_from_command != 'Other':
        filters['category'] = category_from_command
    
    mode_from_command = detect_mode(transcript)
    if mode_from_command != 'Other': # Only add if a specific mode was detected
        filters['payment_mode'] = mode_from_command

    # If it's explicitly a total query, just return the total
    if is_total_query:
        total = Expense.objects.filter(**filters).aggregate(Sum('amount'))['amount__sum'] or 0
        message = f"{message_prefix} {total_type_label} for your query: ₹{total:.2f}"

        print("====================================")
        print("====================================")
        print("====================================")
        print("====================================")
        print("====================================")
        print("====================================")
        return JsonResponse({
            'message': message,
            'html': '', # No table needed for total queries
            'total_amount': float(total), # Send total amount for JS to display
            'is_total_query': True,
        })
    else:
        # Otherwise, filter and return transactions
        expenses = Expense.objects.filter(**filters).order_by('-created_at')
        total_for_filtered_list = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

        if keywords:
            word_q = Q()
            for word in keywords:
                if word.isdigit():
                    word_q |= Q(amount=float(word))
                else:
                    word_q |= (
                        Q(category__icontains=word) |
                        Q(type__icontains=word) |
                        Q(payment_mode__icontains=word) |
                        Q(description__icontains=word)
                    )
            expenses = expenses.filter(word_q)

        
        html = render_to_string('partials/_expense_table.html', {
            'expenses': expenses # Use 'expenses' here to match partial template
        }, request=request) # Pass request to render_to_string if context processors are used

        message = f"✅ Showing results | Total: ₹{total_for_filtered_list:.2f} | Query: '{transcript}'"
        return JsonResponse({
            'message': message,
            'html': html,
            'total_amount': float(total_for_filtered_list),
            'is_total_query': False
        })


@login_required
def profile_view(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        try:
            profile.monthly_income = float(request.POST.get('monthly_income') or 0)
            profile.estimated_monthly_spending = float(request.POST.get('estimated_monthly_spending') or 0)
            
            birthdate_str = request.POST.get('birthdate')
            if birthdate_str:
                profile.birthdate = datetime.strptime(birthdate_str, '%Y-%m-%d').date()
            else:
                profile.birthdate = None # Allow clearing birthdate
                
            profile.save()
            messages.success(request, "✅ Profile updated successfully!")
            return redirect('profile') # Redirect to GET request to show updated data
        except ValueError:
            messages.error(request, "❌ Invalid input for income or spending. Please enter numbers.")
        except Exception as e:
            messages.error(request, f"❌ An error occurred: {str(e)}")

    return render(request, 'profile.html', {'profile': profile})

# Mock views for pages that don't have full implementation yet
@login_required
def history_view(request):
    expenses = Expense.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'history.html', {'expenses': expenses})

@login_required
def reports_view(request):
    # Basic data for reports - can be expanded later
    monthly_expenses = Expense.objects.filter(user=request.user, type='Debit') \
        .extra({'month': "strftime('%%Y-%%m', created_at)"}) \
        .values('month') \
        .annotate(total_spent=Sum('amount')) \
        .order_by('month')
        
    category_expenses = Expense.objects.filter(user=request.user, type='Debit') \
        .values('category') \
        .annotate(total_spent=Sum('amount')) \
        .order_by('-total_spent')

    return render(request, 'reports.html', {
        'monthly_expenses': monthly_expenses,
        'category_expenses': category_expenses
    })

# Basic expense management (CRUD) for demo
@login_required
def edit_expense(request, pk):
    expense = Expense.objects.get(pk=pk, user=request.user)
    if request.method == 'POST':
        try:
            expense.amount = float(request.POST.get('amount'))
            expense.type = request.POST.get('type')
            expense.category = request.POST.get('category')
            expense.payment_mode = request.POST.get('payment_mode')
            expense.description = request.POST.get('description', '')
            expense.save()
            messages.success(request, "✅ Expense updated successfully!")
            return redirect('dashboard') # Redirect to dashboard after edit
        except Exception as e:
            messages.error(request, f"❌ Error updating expense: {str(e)}")

    context = {
        'category_keywords': CATEGORY_KEYWORDS,
        'mode_keywords': MODE_KEYWORDS,
        'expense': expense
    }
    return render(request, 'edit_expense.html', context)

@login_required
def delete_expense(request, pk):
    expense = Expense.objects.get(pk=pk, user=request.user)
    if request.method == 'POST':
        expense.delete()
        messages.success(request, "✅ Expense deleted successfully!")
        return redirect('dashboard') # Redirect to dashboard after delete
    return render(request, 'delete_expense_confirm.html', {'expense': expense})

@login_required
def settings_view(request):
    messages.info(request, "Settings page is under construction. Check back later!")
    return render(request, 'settings.html')