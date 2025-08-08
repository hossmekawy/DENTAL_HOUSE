from django.db import models

class CompanySetting(models.Model):
    # Company Information
    name = models.CharField(max_length=255, default="اسم الشركة", verbose_name="اسم الشركة")
    address = models.TextField(default="123 شارع المثال، الدور الأول\nالقاهرة, مصر", verbose_name="عنوان الشركة")
    phone = models.CharField(max_length=50, default="رقم الهاتف", verbose_name="رقم الهاتف")
    email = models.EmailField(default="info@yourcompany.com", verbose_name="البريد الإلكتروني")

    # Invoice Specific Text
    invoice_title = models.CharField(max_length=100, default="فاتورة", verbose_name="عنوان الفاتورة (e.g., فاتورة)")
    invoice_subtitle = models.CharField(max_length=100, default="فاتورة ضريبية مبسطة", verbose_name="العنوان الفرعي للفاتورة")
    invoice_thank_you_note = models.CharField(max_length=255, default="شكراً لتعاملكم معنا!", verbose_name="رسالة الشكر")
    invoice_footer_note = models.CharField(max_length=255, default="إذا كان لديك أي أسئلة بخصوص هذه الفاتورة، يرجى التواصل معنا.", verbose_name="ملاحظة تذييل الفاتورة")
    website_url = models.CharField(max_length=255, default="yourwebsite.com", verbose_name="رابط الموقع الإلكتروني")

    def __str__(self):
        return "إعدادات الشركة والفواتير"

    def save(self, *args, **kwargs):
        # Ensure that there is only one instance of this model
        self.pk = 1
        super(CompanySetting, self).save(*args, **kwargs)

    @classmethod
    def load(cls):
        # Load the single instance of the settings, creating it if it doesn't exist
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

    class Meta:
        verbose_name = "إعدادات الشركة"
        verbose_name_plural = "إعدادات الشركة"
