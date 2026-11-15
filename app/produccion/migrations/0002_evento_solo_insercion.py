"""RNF08 / SEG-09: el historial es de solo inserción también a nivel de base de datos.

Un trigger de PostgreSQL rechaza cualquier UPDATE o DELETE sobre produccion_evento,
aunque se intente desde el ORM (QuerySet.update/delete), el admin o SQL directo.
"""
from django.db import migrations

CREAR = """
CREATE OR REPLACE FUNCTION produccion_evento_inmutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'produccion_evento es de solo inserción (RNF08)';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER produccion_evento_sin_cambios
BEFORE UPDATE OR DELETE ON produccion_evento
FOR EACH ROW EXECUTE FUNCTION produccion_evento_inmutable();
"""

BORRAR = """
DROP TRIGGER IF EXISTS produccion_evento_sin_cambios ON produccion_evento;
DROP FUNCTION IF EXISTS produccion_evento_inmutable();
"""


class Migration(migrations.Migration):
    dependencies = [("produccion", "0001_initial")]
    operations = [migrations.RunSQL(CREAR, BORRAR)]
