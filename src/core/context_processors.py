from django.conf import settings


def product_context(request):
    return {
        "product_name": "UAO Neumonía",
        "institution": "Universidad Autónoma de Occidente",
        "course": "Desarrollo de Proyectos de Inteligencia Artificial",
        "demo_mode": getattr(settings, "ML_DEMO_MODE", True),
        "support_email": "contacto@javierhenao.com",
    }
