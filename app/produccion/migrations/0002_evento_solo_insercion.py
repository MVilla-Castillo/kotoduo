from django.db import migrations

CREAR = """
CREATE FUNCTION produccion_evento_inmutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'El historial de eventos no se modifica ni se elimina';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER produccion_evento_sin_cambios
BEFORE UPDATE OR DELETE ON produccion_evento
FOR EACH ROW EXECUTE FUNCTION produccion_evento_inmutable();
"""

BORRAR = """
DROP TRIGGER produccion_evento_sin_cambios ON produccion_evento;
DROP FUNCTION produccion_evento_inmutable();
"""


class Migration(migrations.Migration):
    dependencies = [("produccion", "0001_initial")]
    operations = [migrations.RunSQL(CREAR, BORRAR)]
