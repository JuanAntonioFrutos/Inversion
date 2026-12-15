# Inversion

* <a href="https://share.streamlit.io/" target="_blank">Streamlit Share</a> - Soporte web a `finanzas.py`
* <a href="https://console.cron-job.org" target="_blank">Cron-Job Console</a> - Ejecuta llamadas cada 5 min a la action creada en GitHub para ejecutar el flujo de `alerta.yml`, que ejecuta a `vigilante.py`
* <a href="https://www.pythonanywhere.com/" target="_blank">PythonAnyWhere Share</a> - Alojamiento de la app para que no se duerma.



1. ¿Quién despierta a quién? (El papel real de cron-job.org)

    cron-job.org YA NO llama a Streamlit (al cambiarle la URL a [juanksk.pythonanywhere.com/arrancar](https://juanksk.pythonanywhere.com/arrancar)?..., dejó de apuntar a Streamlit).

    Streamlit funciona completamente por su cuenta: solo se enciende cuando tú abres su web (finanzasksk.streamlit.app) en el navegador para mirar tus gráficos o editar tu cartera. Cuando tú guardas un cambio en Streamlit, Streamlit escribe directamente en GitHub.

    cron-job.org solo habla con PythonAnywhere: su única función es darle un toque periódico a tu app Web de Flask (flask_app.py) para asegurarse de que bucle_vigilante.py sigue vivo en segundo plano y levantarlo si PythonAnywhere lo detuvo.

2. ¿Cómo se reparten las piezas exactamente?

    GitHub (Inversion): Es la única fuente de la verdad. Contiene tu código (vigilante.py, app.py), tu cartera (cartera.json) y la memoria de alertas enviadas (alertas_enviadas.json).

    PythonAnywhere (El motor invisible 24/7):

        Tiene una copia clonada de GitHub (~/Inversion), más dos archivos locales exclusivos que no están en GitHub: bucle_vigilante.py (el reloj que espera cada 15 minutos) y flask_app.py (la puerta de entrada HTTP para cron-job.org), además de tu archivo .env con las claves privadas.

        Cada 15 minutos, bucle_vigilante.py descarga lo último de GitHub (git reset --hard origin/main), ejecuta vigilante.py, te avisa por Telegram si hay novedades y sube la memoria actualizada (alertas_enviadas.json) de vuelta a GitHub.

    cron-job.org (El desfibrilador):

        Llama periódicamente a [https://juanksk.pythonanywhere.com/arrancar?key=](https://juanksk.pythonanywhere.com/arrancar?key=).... Si bucle_vigilante.py ya está corriendo, no hace nada; si el servidor lo había detenido, lo vuelve a arrancar.

    Streamlit Cloud (Tu panel visual):

        Lee y escribe directamente en GitHub. Cuando tú abres la web de Streamlit para editar tu cartera o borrar alertas, Streamlit guarda los cambios en GitHub y, en la siguiente ronda de 15 minutos, PythonAnywhere los recoge automáticamente.

Nota importante sobre cron-job.org: Asegúrate de tener un único cronjob activo en cron-job.org (el que apunta a [juanksk.pythonanywhere.com/arrancar?key=](https://juanksk.pythonanywhere.com/arrancar?key=)...). Si tuvieras todavía alguno antiguo apuntando a finanzasksk.streamlit.app, puedes borrarlo sin problema porque ya no hace falta.



