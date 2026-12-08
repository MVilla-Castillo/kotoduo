from django.db import migrations

CREAR = """
CREATE TRIGGER produccion_evento_sin_truncar
BEFORE TRUNCATE ON produccion_evento
FOR EACH STATEMENT EXECUTE FUNCTION produccion_evento_inmutable();
"""

BORRAR = "DROP TRIGGER produccion_evento_sin_truncar ON produccion_evento;"


class Migration(migrations.Migration):
    dependencies = [("produccion", "0004_cambio_de_operario_pedido")]
    operations = [migrations.RunSQL(CREAR, BORRAR)]
