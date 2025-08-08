from django.contrib.auth.models import AbstractUser
from django.db import models

class Role(models.Model):
    """
    يمثل دور المستخدم داخل النظام.
    مثال: 'مدير', 'مشرف', 'موظف'
    """
    name = models.CharField('الاسم', max_length=100, unique=True)

    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'دور'
        verbose_name_plural = 'الأدوار'


class CustomUser(AbstractUser):
    """
    موديل مستخدم مخصص يوسع AbstractUser الخاص بجانغو.
    هذا يسمح لنا بإضافة حقول إضافية إلى موديل المستخدم مع تسميات عربية.
    """
    # تعديل الحقول الأساسية لإضافة verbose_name باللغة العربية
    username = models.CharField(
        'اسم المستخدم',
        max_length=150,
        unique=True,
        help_text='مطلوب. 150 حرفًا أو أقل. أحرف وأرقام ورموز @/./+/-/_ فقط.',
        error_messages={
            'unique': "يوجد مستخدم بهذا الاسم بالفعل.",
        },
    )
    first_name = models.CharField('الاسم الأول', max_length=150, blank=True)
    last_name = models.CharField('الاسم الأخير', max_length=150, blank=True)
    email = models.EmailField('عنوان البريد الإلكتروني', blank=True)
    is_staff = models.BooleanField(
        'عضو في فريق العمل',
        default=False,
        help_text='يحدد ما إذا كان يمكن للمستخدم تسجيل الدخول إلى لوحة التحكم.',
    )
    is_active = models.BooleanField(
        'نشط',
        default=True,
        help_text=(
            'يحدد ما إذا كان يجب معاملة هذا المستخدم على أنه نشط. '
            'قم بإلغاء تحديد هذا بدلاً من حذف الحسابات.'
        ),
    )

    # حقول مخصصة مع verbose_name باللغة العربية
    phone_number = models.CharField('رقم الهاتف', max_length=20, blank=True, null=True)
    address = models.TextField('العنوان', blank=True, null=True)
    profile_picture = models.ImageField('الصورة الشخصية', upload_to='profile_pics/', blank=True, null=True)
    roles = models.ManyToManyField(Role, verbose_name='الأدوار', blank=True)

    def __str__(self):
        return self.username
    
    class Meta(AbstractUser.Meta):
       verbose_name = 'مستخدم'
       verbose_name_plural = 'المستخدمون'
