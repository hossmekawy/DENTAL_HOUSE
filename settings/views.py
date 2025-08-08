from django.shortcuts import render, redirect
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from .models import CompanySetting
from .forms import CompanySettingForm

class SettingsUpdateView(LoginRequiredMixin, View):
    def get(self, request):
        settings = CompanySetting.load()
        form = CompanySettingForm(instance=settings)
        # Pass the instance to the template for the preview
        context = {
            'form': form,
            'settings_instance': settings
        }
        return render(request, 'settings/settings_form.html', context)

    def post(self, request):
        settings = CompanySetting.load()
        form = CompanySettingForm(request.POST, instance=settings)
        if form.is_valid():
            form.save()
            messages.success(request, "تم تحديث الإعدادات بنجاح.")
            return redirect('settings:update')
        
        # If form is not valid, re-render with the instance for the preview
        context = {
            'form': form,
            'settings_instance': settings
        }
        return render(request, 'settings/settings_form.html', context)
