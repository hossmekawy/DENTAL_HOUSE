from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    """
    نموذج لإنشاء مستخدمين جدد، مع تسميات ونصوص مساعدة باللغة العربية.
    """
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'phone_number', 'address', 'profile_picture', 'roles')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # ترجمة حقول كلمة المرور التي لا تأتي مباشرة من الموديل
        self.fields['password1'].label = "كلمة المرور"
        self.fields['password1'].help_text = (
            "<ul>"
            "<li>يجب ألا تكون كلمة المرور شديدة الشبه بمعلوماتك الشخصية الأخرى.</li>"
            "<li>يجب أن تحتوي كلمة المرور على 8 أحرف على الأقل.</li>"
            "<li>لا يمكن أن تكون كلمة المرور شائعة الاستخدام.</li>"
            "<li>لا يمكن أن تكون كلمة المرور رقمية بالكامل.</li>"
            "</ul>"
        )
        self.fields['password2'].label = "تأكيد كلمة المرور"
        self.fields['password2'].help_text = "أدخل كلمة المرور مرة أخرى للتأكيد."

class CustomUserChangeForm(UserChangeForm):
    """
    نموذج لتحديث المستخدمين. سيستخدم تلقائياً التسميات العربية
    من موديل CustomUser.
    """
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'phone_number', 'address', 'profile_picture', 'roles', 'is_active', 'is_staff', 'is_superuser')
