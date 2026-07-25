-- ============================================================
-- SEED: Categorías de afiliación + 10 afiliados sintéticos
-- Idempotente: usa ON CONFLICT DO NOTHING
-- ============================================================

-- ── Categorías ──────────────────────────────────────────────
INSERT INTO categorias_afiliacion_ref (codigo, nombre, descripcion, rango_salario_min, rango_salario_max, porcentaje_endeudamiento_max)
VALUES
  ('A', 'Alto Valor',      'Afiliados con alto poder adquisitivo y salario superior a 4M',  4000000, 15000000, 35.00),
  ('B', 'Medio Alto',      'Afiliados con salario entre 2.5M y 4M',                         2500000,  4000000, 30.00),
  ('C', 'Medio',           'Afiliados con salario entre 1.5M y 2.5M',                       1500000,  2500000, 25.00),
  ('D', 'Básico',          'Afiliados con salario entre 800K y 1.5M',                        800000,  1500000, 20.00)
ON CONFLICT (codigo) DO NOTHING;

-- ── Afiliados sintéticos ────────────────────────────────────
-- 2 por categoría, datos realistas colombianos
INSERT INTO afiliados_sinteticos (
  tipo_identificacion, numero_identificacion, nombres, apellidos, fecha_nacimiento,
  departamento, municipio, email, telefono, salario_base,
  categoria_afiliacion_id, estado_afiliado, regimen_eps, entidad_eps,
  fecha_afiliacion_efectiva, fecha_finalizacion_afiliacion, tipo_afiliado
) VALUES
  -- Categoría A (Alto Valor)
  ('CC', '1020304050', 'Carlos Andrés',   'Martínez Peña',       '1982-03-15', 'Bogotá D.C.',     'Bogotá',      'carlos.martinez@gmail.com',    '3102567890', 8500000,  1, 'ACTIVO', 'CONTRIBUTIVO', 'Sanitas EPS',         '2019-01-10', NULL, 'COTIZANTE'),
  ('CC', '1020304051', 'María Fernanda',  'Gómez Rueda',         '1978-09-22', 'Antioquia',       'Medellín',    'mafergomez@outlook.com',       '3154891234', 12000000, 1, 'ACTIVO', 'CONTRIBUTIVO', 'Sura EPS',            '2018-06-01', NULL, 'COTIZANTE'),

  -- Categoría B (Medio Alto)
  ('CC', '1020304052', 'Andrés Felipe',   'López Castillo',      '1985-07-04', 'Valle del Cauca', 'Cali',        'aflopez@yahoo.com',            '3216784512', 3200000,  2, 'ACTIVO', 'CONTRIBUTIVO', 'Compensar EPS',       '2020-03-15', NULL, 'COTIZANTE'),
  ('CC', '1020304053', 'Laura Camila',    'Rodríguez Díaz',      '1990-11-30', 'Santander',       'Bucaramanga', 'laura.rod@gmail.com',          '3001234567', 3800000,  2, 'ACTIVO', 'CONTRIBUTIVO', 'Fomag',               '2019-08-20', NULL, 'COTIZANTE'),

  -- Categoría C (Medio)
  ('CC', '1020304054', 'Juan Esteban',    'Ramírez Torres',      '1992-01-18', 'Atlántico',       'Barranquilla','jramirez@gmail.com',           '3187654321', 2000000,  3, 'ACTIVO', 'CONTRIBUTIVO', 'Salud Total EPS',     '2021-02-01', NULL, 'COTIZANTE'),
  ('CC', '1020304055', 'Valentina',       'Hernández Ospina',    '1988-05-25', 'Bogotá D.C.',     'Bogotá',      'vhernandez@hotmail.com',       '3229876543', 2300000,  3, 'ACTIVO', 'SUBSIDIADO',  'Nueva EPS',           '2020-11-10', NULL, 'BENEFICIARIO'),

  -- Categoría D (Básico)
  ('CC', '1020304056', 'Santiago',        'García Muñoz',        '1995-12-03', 'Cundinamarca',    'Soacha',     'sgarcia@outlook.com',          '3112345678', 1100000,  4, 'ACTIVO', 'CONTRIBUTIVO', 'Capital Salud EPS',   '2022-01-15', NULL, 'COTIZANTE'),
  ('CC', '1020304057', 'Daniela Alejandra','Vargas Suárez',      '1993-04-12', 'Antioquia',       'Envigado',   'dsvargas@gmail.com',            '3165432198', 1350000,  4, 'ACTIVO', 'CONTRIBUTIVO', 'Sura EPS',            '2021-07-20', NULL, 'COTIZANTE'),

  -- Extras (2 más para completar 10)
  ('CC', '1020304058', 'Pedro Nel',       'Jiménez Arango',      '1980-08-08', 'Valle del Cauca', 'Buga',       'pnjimenez@gmail.com',          '3238765432', 4500000,  2, 'ACTIVO', 'CONTRIBUTIVO', 'EPS Sanitas',         '2019-04-05', NULL, 'COTIZANTE'),
  ('CC', '1020304059', 'Natalia Andrea',  'Restrepo Mejía',      '1987-02-28', 'Caldas',          'Manizales',  'nrestrepo@outlook.com',        '3126547890', 5200000,  1, 'ACTIVO', 'CONTRIBUTIVO', 'Compensar EPS',       '2018-12-01', NULL, 'COTIZANTE')
ON CONFLICT (numero_identificacion) DO NOTHING;
