# services/patient_service.py
from copy import deepcopy
from datetime import datetime
from typing import Optional

from services.user_service import UserService


PATIENT_STATUSES = ["ACTIVO", "RECUPERADO", "DESHABILITADO"]

REPORT_TYPES = [
    "INFORME MÉDICO COMPLETO",
    "HISTORIAL CRONOLÓGICO DE CONSULTAS",
    "RESUMEN ADMINISTRATIVO / MORBILIDAD",
]


class PatientService:
    """
    Servicio demo para el flujo principal de pacientes, primeras valoraciones,
    controles evolutivos de neumonología y generación de reportes.
    Todos los registros se normalizan en MAYÚSCULAS según el Diccionario de Datos.
    """

    _patients: list[dict] = [
        {
            "id": 1,
            "idCard": "15482910",
            "name": "MARÍA FERNANDA GÓMEZ",
            "age": "54",
            "birthDate": "12/03/1972",
            "phone": "0414-7123456",
            "origin": "SAN CRISTÓBAL",
            "status": "ACTIVO",
            "registeredAt": "10/10/2026",
            "updatedAt": "24/11/2026 10:15",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "10/10/2026",
                    "reason": "TOS PERSISTENTE Y DISNEA DE MEDIANOS ESFUERZOS",
                    "currentIllness": "CUADRO DE 3 SEMANAS DE EVOLUCIÓN CON TOS SECA NOCTURNA Y OPRESIÓN TORÁCICA.",
                    "personalHistory": "HIPERTENSIÓN ARTERIAL CONTROLADA",
                    "surgicalHistory": "APENDICECTOMÍA (2008), SIN COMPLICACIONES ANESTÉSICAS",
                    "epidemiology": {
                        "occupation": "DOCENTE",
                        "biomassExposure": "NO",
                        "woodSmoke": "0 HS/A",
                        "birdsExposure": "NO",
                        "smoking": "NO",
                        "ipa": "0",
                        "passiveSmoker": "NO",
                        "alcohol": "OCASIONAL",
                    },
                    "physicalExam": {"fr": "20", "fc": "78", "satO2": "96", "weight": "68"},
                    "functionalExam": "SIBILANCIAS ESPIRATORIAS LEVES EN BASES",
                    "observations": "SE INDICA ESPIROMETRÍA Y CONTROL EN 15 DÍAS.",
                    "idx": "ASMA BRONQUIAL LEVE PERSISTENTE",
                    "rxThorax": {
                        "date": "09/10/2026",
                        "normal": "SI",
                        "findings": "CAMPOS PULMONARES SIN CONSOLIDACIONES NI DERRAMES.",
                    },
                    "spirometry": {
                        "date": "10/10/2026",
                        "result": "PATRÓN OBSTRUCTIVO LEVE CON RESPUESTA POSITIVA A BRONCODILATADOR (+14% FEV1).",
                    },
                    "labs": {
                        "leuc": "7200", "neut": "58", "linf": "34", "hb": "13.2",
                        "hcto": "40", "plaq": "245000", "tp": "12", "tpt": "30",
                        "glic": "92", "urea": "28", "creat": "0.8", "vih": "NO REACTIVO / VDRL NR",
                    },
                    "planning": "BUDESONIDA/FORMOTEROL 160/4.5 MCG CADA 12H. CONTROL EN 15 DÍAS.",
                },
                {
                    "id": 2,
                    "type": "CONTROL",
                    "date": "25/10/2026",
                    "epidemiology": {"occupation": "DOCENTE", "biomassExposure": "NO", "smoking": "NO"},
                    "personalHistory": "SIN NUEVOS ANTECEDENTES",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "18", "fc": "74", "satO2": "97", "weight": "68"},
                    "functionalExam": "MURMULLO VESICULAR CONSERVADO, SIN SIBILANCIAS EN REPOSO",
                    "observations": "DISMINUCIÓN SIGNIFICATIVA DE TOS NOCTURNA. BUENA ADHERENCIA AL INHALADOR.",
                    "idx": "ASMA BRONQUIAL PARCIALMENTE CONTROLADA",
                    "planning": "MANTENER BUDESONIDA/FORMOTEROL 160/4.5 MCG CADA 12H. CONTROL EN 30 DÍAS.",
                },
                {
                    "id": 3,
                    "type": "CONTROL",
                    "date": "24/11/2026",
                    "epidemiology": {"occupation": "DOCENTE", "biomassExposure": "NO", "smoking": "NO"},
                    "personalHistory": "SIN CRISIS EN EL ÚLTIMO MES",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "17", "fc": "72", "satO2": "98", "weight": "67.5"},
                    "functionalExam": "CAMPOS PULMONARES LIMPIOS BILATERALES",
                    "observations": "PACIENTE ASINTOMÁTICA. EXCELENTE TOLERANCIA AL EJERCICIO.",
                    "idx": "ASMA BRONQUIAL BIEN CONTROLADA",
                    "spirometry": {
                        "date": "23/11/2026",
                        "result": "ESPIROMETRÍA DENTRO DE LÍMITES NORMALES (FEV1 94% DEL PREDICHO).",
                    },
                    "planning": "REDUCIR A DOSIS DE MANTENIMIENTO DIARIA. PRÓXIMO CONTROL EN 2 MESES.",
                },
            ],
        },
        {
            "id": 2,
            "idCard": "12890451",
            "name": "CARLOS ALBERTO RAMÍREZ",
            "age": "62",
            "birthDate": "04/07/1964",
            "phone": "0424-7551102",
            "origin": "RUBIO",
            "status": "ACTIVO",
            "registeredAt": "12/08/2026",
            "updatedAt": "28/11/2026 11:15",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "12/08/2026",
                    "reason": "VALORACIÓN PREOPERATORIA Y CONTROL EPOC",
                    "currentIllness": "EXPECTORACIÓN MATUTINA CRÓNICA Y DISNEA AL SUBIR ESCALERAS.",
                    "personalHistory": "EPOC DIAGNOSTICADO HACE 5 AÑOS",
                    "surgicalHistory": "HERNIOPLASTIA INGUINAL (2015)",
                    "epidemiology": {
                        "occupation": "AGRICULTOR",
                        "biomassExposure": "SI - HUMO DE LEÑA",
                        "woodSmoke": "15 HS/A",
                        "birdsExposure": "SI - AVES DE CORRAL",
                        "smoking": "EXFUMADOR",
                        "ipa": "20",
                        "passiveSmoker": "NO",
                        "alcohol": "NO",
                    },
                    "physicalExam": {"fr": "22", "fc": "84", "satO2": "92", "weight": "74"},
                    "functionalExam": "MURMULLO VESICULAR DISMINUIDO GLOBALMENTE",
                    "observations": "REQUIERE OPTIMIZAR BRONCODILATACIÓN ANTES DE PROCEDIMIENTO QUIRÚRGICO.",
                    "idx": "EPOC GOLD II",
                    "rxThorax": {
                        "date": "10/08/2026",
                        "normal": "NO",
                        "findings": "HIPERINSUFLACIÓN PULMONAR Y APLANAMIENTO DIAFRAGMÁTICO.",
                    },
                    "spirometry": {
                        "date": "11/08/2026",
                        "result": "FEV1/FVC 64%, PATRÓN OBSTRUCTIVO MODERADO SIN REVERSIBILIDAD.",
                    },
                    "labs": {
                        "leuc": "8100", "neut": "62", "linf": "30", "hb": "14.8",
                        "hcto": "44", "plaq": "220000", "tp": "12.5", "tpt": "31",
                        "glic": "98", "urea": "32", "creat": "1.0", "vih": "NO REACTIVO / VDRL NR",
                    },
                    "planning": "TIOTROPIO 18 MCG/DÍA + FISIOTERAPIA RESPIRATORIA. CONTROL EN 30 DÍAS.",
                },
                {
                    "id": 2,
                    "type": "CONTROL",
                    "date": "15/09/2026",
                    "epidemiology": {"occupation": "AGRICULTOR", "biomassExposure": "REDUCIDA", "smoking": "EXFUMADOR"},
                    "personalHistory": "SIN EXACERBACIONES",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "20", "fc": "80", "satO2": "94", "weight": "74"},
                    "functionalExam": "LEVE MEJORÍA EN ENTRADA DE AIRE BILATERAL",
                    "observations": "MEJORÍA SUBJETIVA DE LA DISNEA. APTO PARA CIRUGÍA CON PRECAUCIÓN RESPIRATORIA.",
                    "idx": "EPOC GOLD II ESTABLE",
                    "planning": "CONTINUAR TIOTROPIO 18 MCG/DÍA. CONTROL POSTOPERATORIO.",
                },
                {
                    "id": 3,
                    "type": "CONTROL",
                    "date": "28/10/2026",
                    "epidemiology": {"occupation": "AGRICULTOR", "biomassExposure": "NO", "smoking": "EXFUMADOR"},
                    "personalHistory": "POSTOPERATORIO SIN COMPLICACIONES PULMONARES",
                    "surgicalHistory": "COLECISTECTOMÍA LAPAROSCÓPICA (10/10/2026)",
                    "physicalExam": {"fr": "20", "fc": "78", "satO2": "94", "weight": "73"},
                    "functionalExam": "SIN AGREGADOS PATOLÓGICOS",
                    "observations": "EVOLUCIÓN POSTOPERATORIA SATISFACTORIA. MANTENER EJERCICIOS RESPIRATORIOS.",
                    "idx": "EPOC GOLD II ESTABLE POST-QX",
                    "planning": "TIOTROPIO 18 MCG/DÍA + VACUNACIÓN ANTINEUMOCÓCICA.",
                },
                {
                    "id": 4,
                    "type": "CONTROL",
                    "date": "28/11/2026",
                    "epidemiology": {"occupation": "AGRICULTOR", "biomassExposure": "NO", "smoking": "EXFUMADOR"},
                    "personalHistory": "VACUNA ANTINEUMOCÓCICA APLICADA",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "19", "fc": "76", "satO2": "95", "weight": "73.5"},
                    "functionalExam": "MURMULLO VESICULAR DISMINUIDO EN BASES SIN SIBILANCIAS",
                    "observations": "ESTABLE. TOLERA CAMINATAS DE 20 MINUTOS SIN DESATURACIÓN.",
                    "idx": "EPOC GOLD II COMPENSADO",
                    "rxThorax": {
                        "date": "26/11/2026",
                        "normal": "NO",
                        "findings": "SIGNOS CRÓNICOS DE EPOC SIN INFILTRADOS AGUDOS.",
                    },
                    "planning": "SEGUIMIENTO TRIMESTRAL CON ESPIROMETRÍA ANUAL.",
                },
            ],
        },
        {
            "id": 3,
            "idCard": "24510983",
            "name": "ANA LUCÍA HERRERA",
            "age": "31",
            "birthDate": "19/09/1995",
            "phone": "0416-6729901",
            "origin": "TÁRIBA",
            "status": "RECUPERADO",
            "registeredAt": "15/09/2026",
            "updatedAt": "20/10/2026 15:40",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "15/09/2026",
                    "reason": "BRONQUITIS AGUDA POST-VIRAL",
                    "currentIllness": "TOS PRODUCTIVA DE 10 DÍAS TRAS CUADRO GRIPAL.",
                    "personalHistory": "NINGUNO",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {
                        "occupation": "CONTADORA", "biomassExposure": "NO", "woodSmoke": "0",
                        "birdsExposure": "NO", "smoking": "NO", "ipa": "0", "passiveSmoker": "NO", "alcohol": "NO",
                    },
                    "physicalExam": {"fr": "18", "fc": "76", "satO2": "98", "weight": "59"},
                    "functionalExam": "RONCUS AISLADOS QUE CEDEN CON LA TOS",
                    "observations": "CUADRO BRONQUIAL POST-INFECCIOSO SIN SIGNOS DE ALARMA.",
                    "idx": "BRONQUITIS AGUDA POST-VIRAL",
                    "rxThorax": {"date": "14/09/2026", "normal": "SI", "findings": "SIN ALTERACIONES PLEUROPULMONARES."},
                    "planning": "MUCOLÍTICO + HIDRATACIÓN ABUNDANTE. CONTROL EN 15 DÍAS.",
                },
                {
                    "id": 2,
                    "type": "CONTROL",
                    "date": "01/10/2026",
                    "epidemiology": {"occupation": "CONTADORA", "smoking": "NO"},
                    "personalHistory": "MEJORÍA PROGRESIVA",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "17", "fc": "72", "satO2": "99", "weight": "59"},
                    "functionalExam": "MURMULLO VESICULAR NORMAL BILATERAL",
                    "observations": "TOS RESIDUAL MÍNIMA MATUTINA.",
                    "idx": "BRONQUITIS AGUDA EN RESOLUCIÓN",
                    "planning": "COMPLETAR MEDIDAS GENERALES. CONTROL FINAL EN 20 DÍAS.",
                },
                {
                    "id": 3,
                    "type": "CONTROL",
                    "date": "20/10/2026",
                    "epidemiology": {"occupation": "CONTADORA", "smoking": "NO"},
                    "personalHistory": "ASINTOMÁTICA",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "16", "fc": "70", "satO2": "99", "weight": "59.5"},
                    "functionalExam": "EXAMEN PULMONAR COMPLETAMENTE NORMAL",
                    "observations": "RESOLUCIÓN TOTAL DEL CUADRO RESPIRATORIO.",
                    "idx": "PACIENTE SANA — ALTA MÉDICA",
                    "planning": "ALTA DEFINITIVA POR NEUMONOLOGÍA.",
                },
            ],
        },
        {
            "id": 4,
            "idCard": "10945218",
            "name": "ROBERTO ENRIQUE MÉNDEZ",
            "age": "67",
            "birthDate": "22/01/1959",
            "phone": "0414-7093312",
            "origin": "CORDERO",
            "status": "ACTIVO",
            "registeredAt": "05/11/2026",
            "updatedAt": "29/11/2026 16:05",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "05/11/2026",
                    "reason": "FIEBRE, TOS CON EXPECTORACIÓN AMARILLENTA Y DOLOR PLEURÍTICO",
                    "currentIllness": "5 DÍAS DE EVOLUCIÓN CON FIEBRE DE 38.5 C Y MALESTAR GENERAL.",
                    "personalHistory": "DIABETES MELLITUS TIPO 2 CONTROLADA",
                    "surgicalHistory": "CATARATAS OJO DERECHO (2022)",
                    "epidemiology": {
                        "occupation": "COMERCIANTE", "biomassExposure": "NO", "woodSmoke": "0",
                        "birdsExposure": "NO", "smoking": "EXFUMADOR", "ipa": "10", "passiveSmoker": "NO", "alcohol": "NO",
                    },
                    "physicalExam": {"fr": "24", "fc": "92", "satO2": "93", "weight": "79"},
                    "functionalExam": "CREPITANTES EN BASE PULMONAR DERECHA",
                    "observations": "NEUMONÍA AMBULATORIA CURB-65 = 1. INICIO ANTIBIOTICOTERAPIA.",
                    "idx": "NEUMONÍA ADQUIRIDA EN LA COMUNIDAD (BASE DERECHA)",
                    "rxThorax": {
                        "date": "05/11/2026",
                        "normal": "NO",
                        "findings": "OPACIDAD ALVEOLAR EN LÓBULO INFERIOR DERECHO CON BRONCOGRAMA AÉREO.",
                    },
                    "labs": {
                        "leuc": "14200", "neut": "81", "linf": "14", "hb": "13.6",
                        "hcto": "41", "plaq": "290000", "glic": "134", "urea": "36", "creat": "1.1",
                    },
                    "planning": "AMOXICILINA/CLAVULÁNICO + AZITROMICINA POR 7 DÍAS. CONTROL EN 7 DÍAS.",
                },
                {
                    "id": 2,
                    "type": "CONTROL",
                    "date": "13/11/2026",
                    "epidemiology": {"occupation": "COMERCIANTE", "smoking": "EXFUMADOR"},
                    "personalHistory": "AFEBRIL DESDE EL DÍA 3 DE TRATAMIENTO",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "20", "fc": "80", "satO2": "96", "weight": "78.5"},
                    "functionalExam": "DISMINUCIÓN NOTABLE DE CREPITANTES EN BASE DERECHA",
                    "observations": "RESPUESTA CLÍNICA FAVORABLE AL ANTIBIÓTICO.",
                    "idx": "NAC EN RESOLUCIÓN CLÍNICA",
                    "planning": "CONTROL RADIOGRÁFICO EN 15 DÍAS PARA VERIFICAR RESOLUCIÓN.",
                },
                {
                    "id": 3,
                    "type": "CONTROL",
                    "date": "29/11/2026",
                    "epidemiology": {"occupation": "COMERCIANTE", "smoking": "EXFUMADOR"},
                    "personalHistory": "GLICEMIA CONTROLADA",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "18", "fc": "76", "satO2": "97", "weight": "79"},
                    "functionalExam": "CAMPOS PULMONARES SIN CREPITANTES",
                    "observations": "MEJORÍA RADIOLÓGICA DE MÁS DEL 85%.",
                    "idx": "NAC RESUELTA — SEGUIMIENTO PREVENTIVO",
                    "rxThorax": {
                        "date": "28/11/2026",
                        "normal": "SI",
                        "findings": "RESOLUCIÓN PRÁCTICAMENTE COMPLETA DEL INFILTRADO EN BASE DERECHA.",
                    },
                    "planning": "VACUNA ANTIGRIPAL Y CONTROL EN 30 DÍAS PARA ALTA.",
                },
            ],
        },
        {
            "id": 5,
            "idCard": "18734620",
            "name": "ELENA DEL CARMEN TORRES",
            "age": "46",
            "birthDate": "08/05/1980",
            "phone": "0426-5741022",
            "origin": "PALMIRA",
            "status": "DESHABILITADO",
            "registeredAt": "02/06/2026",
            "updatedAt": "02/09/2026 08:45",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "02/06/2026",
                    "reason": "RINITIS ALÉRGICA Y TOS IRRITATIVA",
                    "currentIllness": "ESTORNUDOS MATUTINOS Y TOS SECA AL EXPONERSE AL POLVO.",
                    "personalHistory": "ATOPÍA INFANTIL",
                    "surgicalHistory": "CESÁREA (2012)",
                    "epidemiology": {
                        "occupation": "ADMINISTRADORA", "biomassExposure": "NO", "woodSmoke": "0",
                        "birdsExposure": "NO", "smoking": "NO", "ipa": "0", "passiveSmoker": "SI", "alcohol": "NO",
                    },
                    "physicalExam": {"fr": "18", "fc": "75", "satO2": "99", "weight": "63"},
                    "functionalExam": "AUSCULTACIÓN PULMONAR NORMAL",
                    "observations": "PACIENTE NO ASISTIÓ A CONTROLES POSTERIORES (INACTIVA POR AUSENCIA).",
                    "idx": "SÍNDROME DE TOS DE VÍA AÉREA SUPERIOR / RINITIS ALÉRGICA",
                    "planning": "CORTICOIDE NASAL + ANTIHISTAMÍNICO. CONTROL EN 1 MES.",
                }
            ],
        },
        {
            "id": 6,
            "idCard": "19450321",
            "name": "LUIS EDUARDO PERDOMO",
            "age": "41",
            "birthDate": "14/04/1985",
            "phone": "0414-7331209",
            "origin": "CAPACHO",
            "status": "ACTIVO",
            "registeredAt": "18/09/2026",
            "updatedAt": "22/11/2026 09:20",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "18/09/2026",
                    "reason": "SIBILANCIAS NOCTURNAS Y DISNEA CON EJERCICIO",
                    "currentIllness": "EPISODIOS RECURRENTES DE OPRESIÓN TORÁCICA DESDE HACE 2 MESES.",
                    "personalHistory": "ASMA EN LA INFANCIA",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "MECÁNICO", "biomassExposure": "SI - POLVO/SOLVENTES", "smoking": "NO"},
                    "physicalExam": {"fr": "20", "fc": "80", "satO2": "96", "weight": "76"},
                    "functionalExam": "SIBILANCIAS ESPIRATORIAS BILATERALES",
                    "observations": "INICIO DE TERAPIA INHALADA DE CONTROL.",
                    "idx": "ASMA BRONQUIAL MODERADA PERSISTENTE",
                    "spirometry": {"date": "18/09/2026", "result": "PATRÓN OBSTRUCTIVO MODERADO REVERSIBLE (+16% FEV1)."},
                    "planning": "FLUTICASONA/SALMETEROL CADA 12H. CONTROL EN 30 DÍAS.",
                },
                {
                    "id": 2,
                    "type": "CONTROL",
                    "date": "22/11/2026",
                    "epidemiology": {"occupation": "MECÁNICO", "biomassExposure": "USA MASCARILLA", "smoking": "NO"},
                    "personalHistory": "SIN CRISIS NOCTURNAS",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "18", "fc": "74", "satO2": "98", "weight": "75.5"},
                    "functionalExam": "MURMULLO VESICULAR NORMAL SIN SIBILANCIAS",
                    "observations": "BUENA RESPUESTA TERAPÉUTICA.",
                    "idx": "ASMA BRONQUIAL CONTROLADA",
                    "planning": "MANTENER INHALADOR Y CONTROL EN 2 MESES.",
                },
            ],
        },
        {
            "id": 7,
            "idCard": "11209874",
            "name": "JOSÉ GREGORIO CHACÓN",
            "age": "69",
            "birthDate": "03/11/1957",
            "phone": "0416-6714490",
            "origin": "LA GRITA",
            "status": "ACTIVO",
            "registeredAt": "04/08/2026",
            "updatedAt": "25/11/2026 11:40",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "04/08/2026",
                    "reason": "DISNEA PROGRESIVA Y TOS CRÓNICA PRODUCTIVA",
                    "currentIllness": "LIMITACIÓN PARA CAMINAR MÁS DE 2 CUADRAS.",
                    "personalHistory": "TABAQUISMO PESADO POR 35 AÑOS",
                    "surgicalHistory": "PRÓSTATA (2019)",
                    "epidemiology": {"occupation": "AGRICULTOR", "biomassExposure": "SI - HUMO DE LEÑA", "woodSmoke": "25 HS/A", "smoking": "EXFUMADOR", "ipa": "35"},
                    "physicalExam": {"fr": "24", "fc": "86", "satO2": "90", "weight": "66"},
                    "functionalExam": "DISMINUCIÓN MARCADA DEL MURMULLO VESICULAR",
                    "observations": "REQUIERE REHABILITACIÓN PULMONAR Y DOBLE BRONCODILATACIÓN.",
                    "idx": "EPOC GOLD III SEVERO",
                    "rxThorax": {"date": "03/08/2026", "normal": "NO", "findings": "HIPERINSUFLACIÓN MARCADA Y BULAS APICALES."},
                    "planning": "TIOTROPIO + OLODATEROL DIARIO. CONTROL MENSUAL.",
                },
                {
                    "id": 2,
                    "type": "CONTROL",
                    "date": "25/11/2026",
                    "epidemiology": {"occupation": "RETIRADO", "smoking": "EXFUMADOR"},
                    "personalHistory": "SIN HOSPITALIZACIONES",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "21", "fc": "80", "satO2": "93", "weight": "67"},
                    "functionalExam": "MEJORÍA EN TOLERANCIA AL ESFUERZO",
                    "observations": "SATURACIÓN ESTABLE EN 93% AIRE AMBIENTE.",
                    "idx": "EPOC GOLD III ESTABLE",
                    "planning": "CONTINUAR DOBLE BRONCODILATADOR Y OXIMETRÍA DOMICILIARIA.",
                },
            ],
        },
        {
            "id": 8,
            "idCard": "26341905",
            "name": "VALERIA SOFÍA CASTELLANOS",
            "age": "26",
            "birthDate": "27/06/2000",
            "phone": "0424-7901123",
            "origin": "SAN CRISTÓBAL",
            "status": "ACTIVO",
            "registeredAt": "12/11/2026",
            "updatedAt": "27/11/2026 15:10",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "12/11/2026",
                    "reason": "TOS SECA PERSISTENTE Y SILBIDO EN EL PECHO",
                    "currentIllness": "EMPEORA CON CAMBIOS DE CLIMA Y HUMEDAD.",
                    "personalHistory": "RINITIS ALÉRGICA",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "ESTUDIANTE", "biomassExposure": "NO", "smoking": "NO"},
                    "physicalExam": {"fr": "19", "fc": "76", "satO2": "98", "weight": "56"},
                    "functionalExam": "SIBILANCIAS ESPIRATORIAS FINAS",
                    "observations": "SOSPECHA DE ASMA ALÉRGICA.",
                    "idx": "ASMA BRONQUIAL LEVE INTERMITENTE",
                    "planning": "SALBUTAMOL DE RESCATE + MONTELUKAST 10 MG NOCTURNO.",
                }
            ],
        },
        {
            "id": 9,
            "idCard": "13789420",
            "name": "MIGUEL ÁNGEL DUARTE",
            "age": "58",
            "birthDate": "09/02/1968",
            "phone": "0414-7189932",
            "origin": "SAN ANTONIO",
            "status": "RECUPERADO",
            "registeredAt": "02/10/2026",
            "updatedAt": "05/11/2026 10:00",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "02/10/2026",
                    "reason": "FIEBRE ALTA Y TOS CON EXPECTORACIÓN VERDOSA",
                    "currentIllness": "4 DÍAS DE EVOLUCIÓN CON ESCALOFRÍOS Y DOLOR COSTAL IZQUIERDO.",
                    "personalHistory": "HIPERTENSIÓN LEVE",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "TRANSPORTISTA", "smoking": "NO"},
                    "physicalExam": {"fr": "23", "fc": "90", "satO2": "94", "weight": "82"},
                    "functionalExam": "CREPITANTES EN BASE IZQUIERDA",
                    "observations": "TRATAMIENTO ANTIBIÓTICO AMBULATORIO.",
                    "idx": "NEUMONÍA ADQUIRIDA EN LA COMUNIDAD (BASE IZQUIERDA)",
                    "rxThorax": {"date": "02/10/2026", "normal": "NO", "findings": "CONSOLIDACIÓN EN LÓBULO INFERIOR IZQUIERDO."},
                    "planning": "LEVOFLOXACINA 750 MG/DÍA POR 7 DÍAS.",
                },
                {
                    "id": 2,
                    "type": "CONTROL",
                    "date": "05/11/2026",
                    "epidemiology": {"occupation": "TRANSPORTISTA", "smoking": "NO"},
                    "personalHistory": "ASINTOMÁTICO",
                    "surgicalHistory": "NINGUNO",
                    "physicalExam": {"fr": "17", "fc": "74", "satO2": "98", "weight": "81"},
                    "functionalExam": "CAMPOS PULMONARES LIMPIOS",
                    "observations": "RESOLUCIÓN RADIOLÓGICA COMPLETA.",
                    "idx": "NEUMONÍA ADQUIRIDA EN LA COMUNIDAD — RESUELTA",
                    "planning": "ALTA MÉDICA.",
                },
            ],
        },
        {
            "id": 10,
            "idCard": "17562019",
            "name": "CARMEN CECILIA MORA",
            "age": "49",
            "birthDate": "18/08/1977",
            "phone": "0424-7023341",
            "origin": "COLÓN",
            "status": "ACTIVO",
            "registeredAt": "20/10/2026",
            "updatedAt": "26/11/2026 14:30",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "20/10/2026",
                    "reason": "TOS SECA DE 4 MESES Y DISNEA DE ESFUERZO",
                    "currentIllness": "FATIGA PROGRESIVA SIN FIEBRE NI EXPECTORACIÓN.",
                    "personalHistory": "ARTRITIS REUMATOIDE",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "AMA DE CASA", "biomassExposure": "SI - HUMO DE LEÑA", "birdsExposure": "SI", "smoking": "NO"},
                    "physicalExam": {"fr": "22", "fc": "84", "satO2": "93", "weight": "61"},
                    "functionalExam": "CREPITANTES TIPO VELCRO EN AMBAS BASES",
                    "observations": "SOLICITAR TACAR DE TÓRAX Y ESPIROMETRÍA CON DLCO.",
                    "idx": "FIBROSIS PULMONAR / ENFERMEDAD INTERSTICIAL EN ESTUDIO",
                    "planning": "TACAR DE ALTA RESOLUCIÓN + CONTROL PRIORITARIO.",
                }
            ],
        },
        {
            "id": 11,
            "idCard": "22894510",
            "name": "ANDRÉS FELIPE SÁNCHEZ",
            "age": "34",
            "birthDate": "05/12/1991",
            "phone": "0414-7650012",
            "origin": "TÁRIBA",
            "status": "RECUPERADO",
            "registeredAt": "08/10/2026",
            "updatedAt": "02/11/2026 09:15",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "08/10/2026",
                    "reason": "TOS CON FLEMA TRAS CUADRO VIRAL",
                    "currentIllness": "2 SEMANAS DE TOS PRODUCTIVA SIN FIEBRE.",
                    "personalHistory": "NINGUNO",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "INGENIERO", "smoking": "NO"},
                    "physicalExam": {"fr": "18", "fc": "72", "satO2": "99", "weight": "77"},
                    "functionalExam": "RONCUS DISPERSOS BILATERALES",
                    "observations": "CUADRO AUTOLIMITADO CON BUENA OXIGENACIÓN.",
                    "idx": "BRONQUITIS AGUDA POST-VIRAL",
                    "planning": "HIDRATACIÓN + BRONCODILATADOR SI DISNEA.",
                }
            ],
        },
        {
            "id": 12,
            "idCard": "14102938",
            "name": "HÉCTOR MANUEL VARGAS",
            "age": "55",
            "birthDate": "21/05/1971",
            "phone": "0416-6798804",
            "origin": "SANTA ANA",
            "status": "ACTIVO",
            "registeredAt": "14/11/2026",
            "updatedAt": "30/11/2026 16:45",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "14/11/2026",
                    "reason": "RONQUIDOS INTENSOS Y SOMNOLENCIA DIURNA",
                    "currentIllness": "PAUSAS RESPIRATORIAS NOCTURNAS REFERIDAS POR FAMILIARES.",
                    "personalHistory": "OBESIDAD GRADO I, HTA",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "COMERCIANTE", "smoking": "NO"},
                    "physicalExam": {"fr": "18", "fc": "78", "satO2": "96", "weight": "98"},
                    "functionalExam": "AUSCULTACIÓN PULMONAR SIN AGREGADOS, CUELLO 43 CM",
                    "observations": "ESCALA DE EPWORTH: 15 PUNTOS. INDICAR POLISOMNOGRAFÍA.",
                    "idx": "SÍNDROME DE APNEA OBSTRUCTIVA DEL SUEÑO (SAOS)",
                    "planning": "POLISOMNOGRAFÍA + REDUCCIÓN DE PESO + HIGIENE DEL SUEÑO.",
                }
            ],
        },
        {
            "id": 13,
            "idCard": "16230981",
            "name": "ROSA ELENA ZAMBRANO",
            "age": "51",
            "birthDate": "30/07/1975",
            "phone": "0424-7412289",
            "origin": "RUBIO",
            "status": "ACTIVO",
            "registeredAt": "19/11/2026",
            "updatedAt": "29/11/2026 10:50",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "19/11/2026",
                    "reason": "CONGESTIÓN NASAL CRÓNICA Y TOS NOCTURNA",
                    "currentIllness": "DESCARGA POSTNASAL Y ESTORNUDOS DIARIOS.",
                    "personalHistory": "ALERGIA A ÁCAROS",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "SECRETARIA", "smoking": "NO"},
                    "physicalExam": {"fr": "17", "fc": "73", "satO2": "99", "weight": "64"},
                    "functionalExam": "PULMONES LIMPIOS, MUCOSA NASAL EDEMATOSA",
                    "observations": "SIN COMPROMISO BRONQUIAL ACTUAL.",
                    "idx": "RINITIS ALÉRGICA PERSISTENTE",
                    "planning": "MOMETASONA NASAL + CETIRIZINA 10 MG/DÍA.",
                }
            ],
        },
        {
            "id": 14,
            "idCard": "10458912",
            "name": "PEDRO ANTONIO BECERRA",
            "age": "71",
            "birthDate": "11/01/1955",
            "phone": "0414-7019844",
            "origin": "CORDERO",
            "status": "ACTIVO",
            "registeredAt": "25/09/2026",
            "updatedAt": "24/11/2026 12:10",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "25/09/2026",
                    "reason": "DISNEA DE PEQUEÑOS ESFUERZOS Y TOS MATUTINA",
                    "currentIllness": "EXACERBACIÓN LEVE HACE 10 DÍAS.",
                    "personalHistory": "EPOC, EXPOSICIÓN CRÓNICA A HUMO DE LEÑA",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "PANADERO ARTESANAL", "biomassExposure": "SI - HORNO DE LEÑA", "woodSmoke": "30 HS/A", "smoking": "EXFUMADOR", "ipa": "15"},
                    "physicalExam": {"fr": "22", "fc": "82", "satO2": "92", "weight": "69"},
                    "functionalExam": "ESPIRACIÓN PROLONGADA CON SIBILANCIAS ESCASAS",
                    "observations": "AJUSTE DE BRONCODILATADOR DE ACCIÓN LARGA.",
                    "idx": "EPOC GOLD II POR BIOMASA",
                    "planning": "TIOTROPIO + SALBUTAMOL DE RESCATE. CONTROL EN 30 DÍAS.",
                }
            ],
        },
        {
            "id": 15,
            "idCard": "25109482",
            "name": "DANIELA PATRICIA ROJAS",
            "age": "28",
            "birthDate": "16/10/1998",
            "phone": "0426-5789103",
            "origin": "PALMIRA",
            "status": "ACTIVO",
            "registeredAt": "26/11/2026",
            "updatedAt": "01/12/2026 08:30",
            "consultations": [
                {
                    "id": 1,
                    "type": "PRIMERA VALORACIÓN",
                    "date": "26/11/2026",
                    "reason": "FALTA DE AIRE CON HUMO Y PERFUMES",
                    "currentIllness": "TOS SECA Y SIBILANCIAS EN HORARIO NOCTURNO.",
                    "personalHistory": "DERMATITIS ATÓPICA",
                    "surgicalHistory": "NINGUNO",
                    "epidemiology": {"occupation": "DISEÑADORA", "smoking": "NO"},
                    "physicalExam": {"fr": "19", "fc": "78", "satO2": "97", "weight": "58"},
                    "functionalExam": "SIBILANCIAS ESPIRATORIAS LEVES",
                    "observations": "PENDIENTE ESPIROMETRÍA CON BRONCODILATADOR.",
                    "idx": "ASMA BRONQUIAL LEVE PERSISTENTE",
                    "planning": "BUDESONIDA INHALADA + CONTROL CON ESPIROMETRÍA EN 15 DÍAS.",
                }
            ],
        },
    ]

    @staticmethod
    def _upper_dict(data: dict) -> dict:
        out = {}
        for k, v in (data or {}).items():
            if isinstance(v, str):
                out[k] = v.strip().upper()
            elif isinstance(v, dict):
                out[k] = PatientService._upper_dict(v)
            else:
                out[k] = v
        return out

    @classmethod
    def list_patients(cls, query: str = "") -> list[dict]:
        """Filtra pacientes por nombre, ID numérico o cédula."""
        q = query.strip().upper()
        if not q:
            return [deepcopy(p) for p in cls._patients]
        return [
            deepcopy(p)
            for p in cls._patients
            if q in p["name"]
            or q in p["idCard"]
            or q == str(p["id"])
        ]

    @classmethod
    def get_by_id(cls, patient_id: int) -> Optional[dict]:
        for p in cls._patients:
            if p["id"] == patient_id:
                return deepcopy(p)
        return None

    @classmethod
    def register_first_assessment(
        cls,
        patient_data: dict,
        consultation_data: dict,
    ) -> tuple[bool, str, Optional[dict]]:
        """Crea un nuevo paciente y su primera valoración clínica."""
        p_clean = cls._upper_dict(patient_data)
        c_clean = cls._upper_dict(consultation_data)

        name = p_clean.get("name", "")
        id_card = p_clean.get("idCard", "")
        age = p_clean.get("age", "")
        origin = p_clean.get("origin", "")

        if not name or not id_card or not age:
            return False, "Nombre completo, cédula y edad son obligatorios.", None

        ok_id, err_id = UserService.validate_id_card(id_card)
        if not ok_id:
            return False, err_id, None

        if any(p["idCard"] == id_card for p in cls._patients):
            return (
                False,
                "Ya existe un paciente registrado con esa cédula. Usa el submódulo de Control.",
                None,
            )

        if not c_clean.get("reason"):
            return False, "Debes indicar el motivo de valoración del paciente.", None

        today = datetime.now().strftime("%d/%m/%Y")
        now_ts = datetime.now().strftime("%d/%m/%Y %H:%M")
        new_id = max((p["id"] for p in cls._patients), default=0) + 1

        consultation = {
            "id": 1,
            "type": "PRIMERA VALORACIÓN",
            "date": today,
            **c_clean,
        }

        new_patient = {
            "id": new_id,
            "idCard": id_card,
            "name": name,
            "age": age,
            "birthDate": p_clean.get("birthDate", ""),
            "phone": p_clean.get("phone", ""),
            "origin": origin or "NO ESPECIFICADA",
            "status": "ACTIVO",
            "registeredAt": today,
            "updatedAt": now_ts,
            "consultations": [consultation],
        }
        cls._patients.insert(0, new_patient)
        return (
            True,
            f"Primera valoración registrada para {name} (ID #{new_id}).",
            deepcopy(new_patient),
        )

    @classmethod
    def register_control(
        cls,
        patient_id: int,
        control_data: dict,
        new_status: str,
    ) -> tuple[bool, str, Optional[dict]]:
        """Agrega un registro de control evolutivo a un paciente existente y actualiza su estado."""
        patient = next((p for p in cls._patients if p["id"] == patient_id), None)
        if patient is None:
            return False, "Paciente no encontrado.", None

        c_clean = cls._upper_dict(control_data)
        status = new_status.strip().upper()
        if status not in PATIENT_STATUSES:
            return False, "Estado de paciente no válido.", None

        if not c_clean.get("observations") and not c_clean.get("idx"):
            return False, "Agrega al menos las observaciones clínicas o el diagnóstico (IDX).", None

        today = datetime.now().strftime("%d/%m/%Y")
        next_consult_id = max((c["id"] for c in patient["consultations"]), default=0) + 1

        control_record = {
            "id": next_consult_id,
            "type": "CONTROL",
            "date": today,
            **c_clean,
        }
        patient["consultations"].append(control_record)
        patient["status"] = status
        patient["updatedAt"] = datetime.now().strftime("%d/%m/%Y %H:%M")

        return (
            True,
            f"Control #{next_consult_id} guardado para {patient['name']} (Estado: {status}).",
            deepcopy(patient),
        )

    @classmethod
    def update_patient(
        cls,
        patient_id: int,
        data: dict,
    ) -> tuple[bool, str, Optional[dict]]:
        """Modifica los datos personales de un paciente y registra la fecha de última actualización."""
        patient = next((p for p in cls._patients if p["id"] == patient_id), None)
        if patient is None:
            return False, "Paciente no encontrado.", None

        clean = cls._upper_dict(data)
        name = clean.get("name", "")
        id_card = clean.get("idCard", "")
        age = clean.get("age", "")

        if not name or not id_card or not age:
            return False, "Nombre completo, cédula y edad son obligatorios.", None

        ok_id, err_id = UserService.validate_id_card(id_card)
        if not ok_id:
            return False, err_id, None

        if any(p["id"] != patient_id and p["idCard"] == id_card for p in cls._patients):
            return False, "Ya existe otro paciente registrado con esa cédula.", None

        patient["name"] = name
        patient["idCard"] = id_card
        patient["age"] = age
        patient["birthDate"] = clean.get("birthDate", "")
        patient["phone"] = clean.get("phone", "")
        patient["origin"] = clean.get("origin", "") or "NO ESPECIFICADA"
        patient["updatedAt"] = datetime.now().strftime("%d/%m/%Y %H:%M")

        return True, "Datos del paciente actualizados correctamente.", deepcopy(patient)

    @classmethod
    def update_status(cls, patient_id: int, new_status: str) -> tuple[bool, str]:
        patient = next((p for p in cls._patients if p["id"] == patient_id), None)
        if patient is None:
            return False, "Paciente no encontrado."
        status = new_status.strip().upper()
        if status not in PATIENT_STATUSES:
            return False, "Estado inválido."
        patient["status"] = status
        patient["updatedAt"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        return True, f"Estado actualizado a {status}."

    @classmethod
    def delete_patient(cls, patient_id: int) -> tuple[bool, str]:
        target = next((p for p in cls._patients if p["id"] == patient_id), None)
        if target is None:
            return False, "Paciente no encontrado."
        cls._patients = [p for p in cls._patients if p["id"] != patient_id]
        return True, f"Registro de {target['name']} eliminado."

    @classmethod
    def get_pathology_frequencies(cls) -> list[dict]:
        """
        Calcula la frecuencia (cantidad y porcentaje) con la que se presenta cada
        patología respiratoria entre los pacientes registrados.
        """
        categories = [
            ("ASMA BRONQUIAL", ("ASMA",)),
            ("EPOC", ("EPOC",)),
            ("NEUMONÍA (NAC)", ("NEUMONÍA", "NEUMONIA", "NAC")),
            ("BRONQUITIS AGUDA", ("BRONQUITIS",)),
            ("RINITIS ALÉRGICA", ("RINITIS", "VÍA AÉREA SUPERIOR")),
            ("FIBROSIS / INTERSTICIAL", ("FIBROSIS", "INTERSTICIAL")),
            ("APNEA DEL SUEÑO (SAOS)", ("APNEA", "SAOS")),
        ]

        counts: dict[str, int] = {}
        total_patients = len(cls._patients)

        for p in cls._patients:
            consults = p.get("consultations", [])
            if not consults:
                continue
            # Usar el IDX más descriptivo (o el primero si el último es "ALTA MÉDICA")
            text_pool = " ".join(
                f"{c.get('idx', '')} {c.get('reason', '')}" for c in consults
            ).upper()

            matched = "OTRAS PATOLOGÍAS"
            for label, keywords in categories:
                if any(kw in text_pool for kw in keywords):
                    matched = label
                    break
            counts[matched] = counts.get(matched, 0) + 1

        results = []
        for name, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            pct = round((count / total_patients) * 100, 1) if total_patients > 0 else 0.0
            results.append({"pathology": name, "count": count, "percentage": pct})
        return results

    @classmethod
    def _resolve_consultations(
        cls,
        patient: dict,
        consultation_id: Optional[int],
    ) -> list[dict]:
        consultations = patient.get("consultations", [])
        if consultation_id is not None:
            found = [c for c in consultations if c.get("id") == consultation_id]
            if found:
                return found
        return consultations

    @classmethod
    def generate_patient_report(
        cls,
        patient_id: int,
        report_type: str,
        consultation_id: Optional[int] = None,
    ) -> tuple[bool, str, str]:
        """
        Genera reportes clínicos/administrativos en texto plano (.txt).
        Si `consultation_id` es un entero, enfoca el reporte en esa consulta específica.
        """
        patient = cls.get_by_id(patient_id)
        if patient is None:
            return False, "Paciente no encontrado.", ""

        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        all_consultations = patient.get("consultations", [])
        selected_list = cls._resolve_consultations(patient, consultation_id)
        target_consult = selected_list[-1] if selected_list else {}

        scope_label = (
            f"Consulta #{target_consult.get('id')} ({target_consult.get('date', '—')} — {target_consult.get('type', '—')})"
            if consultation_id is not None and target_consult
            else f"Todas / Última ({len(all_consultations)} consulta(s))"
        )

        header = [
            "==================================================================",
            f"   {report_type}",
            "   HISTORIA CLÍNICA DE NEUMONOLOGÍA — DRA. ALICE",
            "==================================================================",
            f"Fecha de emisión: {now}  |  Alcance: {scope_label}",
            f"PACIENTE: {patient['name']} (ID #{patient['id']})   EDAD: {patient['age']} AÑOS",
            f"C.I: {patient['idCard']}   TELEF CEL: {patient.get('phone') or '—'}   PROVENIENCIA: {patient.get('origin') or '—'}",
            f"ESTADO: {patient['status']}   INGRESO: {patient.get('registeredAt', '—')}   ÚLT. MOD.: {patient.get('updatedAt', '—')}",
            "------------------------------------------------------------------",
        ]

        if report_type == "RESUMEN ADMINISTRATIVO / MORBILIDAD":
            lines = header + [
                f"Total de consultas registradas: {len(all_consultations)}",
                f"Consulta de referencia: {target_consult.get('date', '—')} ({target_consult.get('type', '—')})",
                f"Impresión Diagnóstica (IDX): {target_consult.get('idx') or 'NO REGISTRADA'}",
                f"Planificación vigente: {target_consult.get('planning') or 'NO REGISTRADA'}",
                "==================================================================",
            ]
            return True, "Reporte generado.", "\n".join(lines)

        if report_type == "HISTORIAL CRONOLÓGICO DE CONSULTAS":
            lines = list(header)
            if not selected_list:
                lines.append("Sin consultas registradas.")
            for c in selected_list:
                pe = c.get("physicalExam", {})
                lines.extend(
                    [
                        f"[{c.get('date', '—')}] {c.get('type', 'CONSULTA')} (#{c.get('id', '')})",
                        f"  Signos: FR {pe.get('fr', '—')} RPM | FC {pe.get('fc', '—')} LPM | "
                        f"SatO2 {pe.get('satO2', '—')}% | Peso {pe.get('weight', '—')} KG",
                        f"  Observaciones: {c.get('observations') or '—'}",
                        f"  IDX: {c.get('idx') or '—'}",
                        f"  Planificación: {c.get('planning') or '—'}",
                        "------------------------------------------------------------------",
                    ]
                )
            return True, "Reporte generado.", "\n".join(lines)

        # INFORME MÉDICO COMPLETO (estructura de INFORME MEDICO DE NEUMONOLOGIA.docx)
        epi = target_consult.get("epidemiology", {})
        pe = target_consult.get("physicalExam", {})
        rx = target_consult.get("rxThorax")
        sp = target_consult.get("spirometry")
        labs = target_consult.get("labs")

        lines = header + [
            f"CONSULTA EVALUADA: #{target_consult.get('id', '—')} — {target_consult.get('type', '—')} ({target_consult.get('date', '—')})",
            f"MOTIVO DE VALORACIÓN: {target_consult.get('reason') or 'CONTROL EVOLUTIVO'}",
            f"ENFERMEDAD ACTUAL: {target_consult.get('currentIllness') or '—'}",
            f"ANTECEDENTES PERSONALES: {target_consult.get('personalHistory') or '—'}",
            f"ANTECEDENTES QUIRÚRGICOS Y ANESTÉSICOS: {target_consult.get('surgicalHistory') or '—'}",
            f"EPIDEMIOLÓGICOS: OCUPACIÓN: {epi.get('occupation', '—')} | BIOMASA: {epi.get('biomassExposure', '—')} | "
            f"HUMO DE LEÑA: {epi.get('woodSmoke', '—')} | AVES: {epi.get('birdsExposure', '—')}",
            f"HÁBITOS: TABAQUISMO: {epi.get('smoking', '—')} | IPA: {epi.get('ipa', '—')} | "
            f"FUMADOR PASIVO: {epi.get('passiveSmoker', '—')} | ALCOHÓLICOS: {epi.get('alcohol', '—')}",
            f"EXAMEN FUNCIONAL: {target_consult.get('functionalExam') or '—'}",
            f"EXAMEN FÍSICO: FR: {pe.get('fr', '—')} RPM | FC: {pe.get('fc', '—')} LPM | "
            f"SatO2: {pe.get('satO2', '—')}% | PESO: {pe.get('weight', '—')} KG",
            f"OBSERVACIONES: {target_consult.get('observations') or '—'}",
        ]

        if rx:
            lines.append(
                f"RX DE TÓRAX (FECHA: {rx.get('date') or '—'} | NORMAL: {rx.get('normal') or '—'}): "
                f"{rx.get('findings') or '—'}"
            )
        if sp:
            lines.append(f"ESPIROMETRÍA ({sp.get('date') or '—'}): {sp.get('result') or '—'}")
        if labs:
            lab_str = ", ".join(f"{k.upper()}: {v}" for k, v in labs.items())
            lines.append(f"LABORATORIOS PREOPERATORIOS: {lab_str}")

        lines.extend(
            [
                f"IDX: {target_consult.get('idx') or '—'}",
                f"PLANIFICACIÓN / TRATAMIENTO: {target_consult.get('planning') or '—'}",
                "==================================================================",
            ]
        )
        return True, "Reporte generado.", "\n".join(lines)

    @classmethod
    def generate_general_morbidity_report(cls, status_filter: str = "TODOS") -> str:
        """Genera un reporte consolidado de historias clínicas según filtro de estado."""
        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        patients = cls.list_patients()
        if status_filter != "TODOS":
            patients = [p for p in patients if p["status"] == status_filter]

        activos = sum(1 for p in cls._patients if p["status"] == "ACTIVO")
        recuperados = sum(1 for p in cls._patients if p["status"] == "RECUPERADO")
        deshabilitados = sum(1 for p in cls._patients if p["status"] == "DESHABILITADO")

        lines = [
            "==================================================================",
            "   REPORTE GENERAL DE HISTORIAS CLÍNICAS Y MORBILIDAD",
            "   CONSULTORIO DE NEUMONOLOGÍA — DRA. ALICE",
            "==================================================================",
            f"Fecha de emisión: {now}  |  Filtro aplicado: {status_filter}",
            f"Totales globales -> Activos: {activos} | Recuperados: {recuperados} | Deshabilitados: {deshabilitados}",
            f"Registros en este reporte: {len(patients)}",
            "------------------------------------------------------------------",
        ]
        for idx, p in enumerate(patients, start=1):
            last_idx = p["consultations"][-1].get("idx", "—") if p["consultations"] else "—"
            lines.extend(
                [
                    f"{idx}. [ID #{p['id']}] {p['name']} — C.I: {p['idCard']} ({p['age']} años)",
                    f"   Proveniencia: {p.get('origin', '—')} | Estado: {p['status']} | Consultas: {len(p['consultations'])}",
                    f"   Último IDX: {last_idx}",
                    "------------------------------------------------------------------",
                ]
            )
        return "\n".join(lines)
