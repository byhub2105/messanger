from django.shortcuts import render, redirect , get_object_or_404
from django.contrib.auth import login,logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta
from .forms import RegisterForm,LoginForm,MessageForm,ProfileForm
from .models import Profile,Message

def get_or_create_profile(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile
def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return redirect('login')
def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            get_or_create_profile(user)
            login(request,user)
            messages.success(request,f'Вітаємо,{user.first_name}!')
            return redirect('dashboard')
        messages.error(request,'Будь ласка переробіть форму')
    else:
        form = RegisterForm()
    return render(request,'accounts/register.html',{'form':form})
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = LoginForm(request,data=request.POST)
        if form.is_valid():
            user = form.get_user()
            get_or_create_profile(user)
            login(request,user)
            messages.success(request,f'З поверненням, {user.first_name or user.last_name}')
            return redirect(request.GET.get('next','dashboard'))
        messages.error(request,'Невірний логін або пароль')
    else:
        form = LoginForm()
    return render(request,'accounts/login.html',{'form':form})

def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request,'Ви успішно вийшли')
    return redirect('login')

@login_required
def dashboard_view(request):
    profile = get_or_create_profile(request.user)
    unread_messages = request.user.received_messages.filter(is_read=False).count()
    recent_messages = request.user.received_messages.select_related('sender')[:5]
    context = {
        'profile':profile,
        'unread_messages':unread_messages,
        'recent_messages':recent_messages
    }
    return render(request,'accounts/dashboard.html',context)

@login_required
def profile_view(request):
    profile = get_or_create_profile(request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST,request.FILES,instance=profile)
        form.fields['first_name'].initial = request.user.first_name
        form.fields['last_name'].initial = request.user.last_name
        form.fields['email'].initial = request.user.email
        if form.is_valid():
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()
            form.save()
            messages.success(request,'Профіль оновлено')
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile,initial={
            'first_name':request.user.first_name,
            'last_name':request.user.last_name,
            'email':request.user.email
        })
    return render(request,'accounts/profile.html',{'form':form,'profile':profile})

@login_required
def messages_inbox(request):
    profile = get_or_create_profile(request.user)
    inbox = request.user.received_messages.select_related('sender').all()
    sent = request.user.sent_messages.select_related('recipient').all()
    unread_count = inbox.filter(is_read=False).count()
    if request.method == 'POST':
        form = MessageForm(request.POST, current_user=request.user)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user
            msg.recipient = form.cleaned_data['recipient'] 
            msg.save()
            messages.success(request, f'Повідомлення надіслано до {msg.recipient.get_full_name() or msg.recipient.username}')
            return redirect('messages_inbox')
    else:
        form = MessageForm(current_user=request.user)
        
    return render(request, 'accounts/messages.html', {
        'received_messages': inbox, 
        'sent_messages': sent,
        'form': form,
        'unread_count': unread_count,
        'profile': profile
    })

@login_required
def message_read(request,pk):
    msg = get_object_or_404(Message,pk=pk,recipient=request.user)
    if not msg.is_read:
        msg.is_read = True
        msg.save()
    return render(request,'accounts/message_detail.html',{
        'msg':msg,'profile':get_or_create_profile(request.user)
    })
