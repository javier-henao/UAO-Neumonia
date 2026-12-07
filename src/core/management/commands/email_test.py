"""Prueba de entrega de correo.

Uso:
    uv run python manage.py email_test --to javier.henao@outlook.com
"""

from __future__ import annotations

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Envía un correo de prueba con la configuración SMTP actual."

    def add_arguments(self, parser):
        parser.add_argument(
            "--to",
            required=True,
            help="Destinatario de la prueba.",
        )

    def handle(self, *args, **options):
        recipient = options["to"]
        backend = settings.EMAIL_BACKEND
        self.stdout.write(f"Backend: {backend}")
        self.stdout.write(f"Host: {settings.EMAIL_HOST}:{settings.EMAIL_PORT}")
        self.stdout.write(f"Usuario: {settings.EMAIL_HOST_USER or '(sin usuario)'}")
        self.stdout.write(f"Remitente: {settings.DEFAULT_FROM_EMAIL}")

        if backend.endswith("console.EmailBackend"):
            self.stdout.write(
                self.style.WARNING(
                    "El backend es consola: el correo se imprime en el log y NO se envía. "
                    "Configura DJANGO_EMAIL_BACKEND=smtp.EmailBackend en .env."
                )
            )
            return

        if backend.endswith("locmem.EmailBackend"):
            self.stdout.write(
                self.style.WARNING("El backend es en memoria (pruebas); no sale a Internet.")
            )
            return

        try:
            sent = send_mail(
                subject="Prueba de correo - UAO Neumonía",
                message=(
                    "Este es un correo de prueba enviado desde la plataforma UAO Neumonía.\n"
                    "Si lo recibes, la configuración SMTP funciona.\n"
                ),
                from_email=None,
                recipient_list=[recipient],
                fail_silently=False,
            )
        except Exception as exc:
            raise CommandError(f"Falló el envío: {exc}") from exc

        if sent:
            self.stdout.write(
                self.style.SUCCESS(f"Correo aceptado por el servidor para {recipient}.")
            )
            self.stdout.write("Revisa la bandeja de entrada y la carpeta de spam.")
        else:
            raise CommandError("El servidor no aceptó el mensaje.")
