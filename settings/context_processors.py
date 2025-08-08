from .models import CompanySetting

def company_settings(request):
    """
    Makes the company settings available in the context of all templates.
    """
    return {
        'company_settings': CompanySetting.load()
    }
