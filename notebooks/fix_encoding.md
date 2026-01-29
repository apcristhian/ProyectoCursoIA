# Fix for UnicodeEncodeError

## Problem
Windows uses cp1252 encoding by default, which doesn't support Unicode characters like `≥`, `<`, `>` and other medical symbols.

## Solution
In your notebook, in the cell with the `crear_knowledge_base()` function, you need to add `encoding='utf-8'` to BOTH `write_text()` calls.

### Change 1: Diabetes document (around line 612)
**Before:**
```python
dm2_doc.write_text("""
CLINICAL GUIDELINE: TYPE 2 DIABETES MELLITUS
...
""")
```

**After:**
```python
dm2_doc.write_text("""
CLINICAL GUIDELINE: TYPE 2 DIABETES MELLITUS
...
""", encoding='utf-8')
```

### Change 2: Heart Failure document (around line 655)
**Before:**
```python
hf_doc.write_text("""
GUIDELINE: CONGESTIVE HEART FAILURE (CHF)
...
""")
```

**After:**
```python
hf_doc.write_text("""
GUIDELINE: CONGESTIVE HEART FAILURE (CHF)
...
""", encoding='utf-8')
```

## Complete Fixed Function

Here's the complete fixed function you can copy-paste into your notebook cell:

```python
def crear_knowledge_base():
    """
    Crea documentos médicos de ejemplo en la carpeta medical_knowledge/
    """
    print("\n📚 Creando knowledge base médica...")

    # Documento: Diabetes Mellitus tipo 2
    dm2_doc = KNOWLEDGE_BASE_DIR / "diabetes_guideline.txt"
    if not dm2_doc.exists():
        dm2_doc.write_text("""
CLINICAL GUIDELINE: TYPE 2 DIABETES MELLITUS

DIAGNOSIS:
- Fasting glucose ≥126 mg/dL (7.0 mmol/L)
- HbA1c ≥6.5%
- Random glucose ≥200 mg/dL with symptoms

COMMON COMPLICATIONS:
1. Cardiovascular (MI, Heart Failure)
   - T2DM increases cardiovascular risk 2-4x
   - Frequent association with hypertension

2. Diabetic nephropathy
3. Retinopathy
4. Neuropathy

PHARMACOLOGIC TREATMENT:
First-line: Metformin 500-850mg
- Contraindications: Decompensated heart failure, renal insufficiency
- Adverse effects: GI intolerance, lactic acidosis (rare)

HYPERTENSION IN DIABETICS:
Goal: BP <140/90 mmHg
Preferred drugs:
- ACE inhibitors (Enalapril, Lisinopril)
- ARBs (Losartan, Valsartan)
  * Losartan 50-100mg/day
  * Nephroprotective
  * Well tolerated in diabetics

ALARM SYMPTOMS:
- Sudden dyspnea: consider heart failure (especially if T2DM + HTN)
- Chest pain: silent MI common in diabetics
- Lower limb edema: heart failure or nephropathy

REFERENCE: Adapted from ADA Standards of Medical Care in Diabetes 2024
        """, encoding='utf-8')
        print("  ✅ Documento DM2 creado")

    # Documento: Insuficiencia Cardíaca
    hf_doc = KNOWLEDGE_BASE_DIR / "heart_failure.txt"
    if not hf_doc.exists():
        hf_doc.write_text("""
GUIDELINE: CONGESTIVE HEART FAILURE (CHF)

RISK FACTORS:
- Hypertension (main cause)
- Diabetes Mellitus
- Coronary artery disease
- Advanced age (>65 years)

CLINICAL PRESENTATION:
Symptoms:
- Exertional dyspnea (cardinal symptom)
- Orthopnea
- Paroxysmal nocturnal dyspnea
- Fatigue
- Lower limb edema

Signs:
- Tachycardia
- Pulmonary crackles
- Jugular venous distension
- Hepatomegaly

DIAGNOSIS:
1. Echocardiogram (Gold standard)
   - Evaluate EF (ejection fraction)
2. BNP/Pro-BNP
   - BNP >100 pg/mL suggests HF
3. Chest X-ray
   - Cardiomegaly, pulmonary congestion

TREATMENT:
General measures:
- Salt restriction (<2g/day)
- Fluid control
  - Moderate exercise (when stable)

Pharmacologic:
- Diuretics (furosemide)
- ACE inhibitors/ARBs (continue if already taking)
- ⚠️ METFORMIN: CONTRAINDICATED in decompensated HF
  * Risk of lactic acidosis
  * Temporarily suspend

DIABETIC PATIENT WITH HF:
- Adjust hypoglycemics (avoid metformin)
- Strict BP control
- Frequent monitoring

REFERENCE: ESC Guidelines for Heart Failure 2024
        """, encoding='utf-8')
        print("  ✅ Documento HF creado")

    print(f"✅ Knowledge base en: {KNOWLEDGE_BASE_DIR.absolute()}")
```

## After Making Changes
1. Find the cell with `crear_knowledge_base()` function in your notebook
2. Replace the entire function with the fixed version above
3. Re-run that cell to update the function
4. Run your main() function again
