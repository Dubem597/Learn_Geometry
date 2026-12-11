
from pathlib import Path
from owlready2 import get_ontology


# ==========================================
# LEARN GEOMETRY - ONTOLOGY ENGINE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

ONTOLOGY_PATH = (
    BASE_DIR / "ontology" / "learn_geometry_ontology.owl"
)


# ==========================================
# LOAD ONTOLOGY
# ==========================================

def load_ontology():

    if not ONTOLOGY_PATH.exists():
        raise FileNotFoundError(
            f"Ontology file not found: {ONTOLOGY_PATH}"
        )

    ontology = get_ontology(str(ONTOLOGY_PATH)).load()

    print("Learn Geometry ontology loaded successfully!")

    return ontology


# ==========================================
# HELPER: RETRIEVE PROPERTY VALUES
# ==========================================

def get_property_value(value):

    if isinstance(value, list):
        return value[0] if value else None

    return value


# ==========================================
# RETRIEVE GEOMETRIC SHAPES
# ==========================================

def get_shapes(ontology):

    shapes = [
        "SquareConcept",
        "RectangleConcept",
        "TriangleConcept",
        "CircleConcept"
    ]

    results = []

    for name in shapes:

        item = ontology.search_one(iri="*" + name)

        if item:
            label = get_property_value(item.label)

            results.append(
                label if label else name
            )

    return results


# ==========================================
# RETRIEVE LEARNING MODULES
# ==========================================

def get_learning_modules(ontology):

    modules = [
        "ModuleUnderstanding2DShapes",
        "ModulePerimeterAndArea"
    ]

    results = []

    for name in modules:

        item = ontology.search_one(iri="*" + name)

        if item:
            label = get_property_value(item.label)

            results.append(
                label if label else name
            )

    return results


# ==========================================
# RETRIEVE GEOMETRIC FORMULAS
# ==========================================

def get_formulas(ontology):

    formula_names = [
        "SquarePerimeterFormula",
        "RectanglePerimeterFormula",
        "SquareAreaFormula",
        "RectangleAreaFormula"
    ]

    results = []

    for name in formula_names:

        formula = ontology.search_one(iri="*" + name)

        if not formula:
            continue

        label = get_property_value(formula.label)

        formula_text = get_property_value(
            formula.formulaText
        )

        formula_expression = get_property_value(
            formula.formulaExpression
        )

        applicable_shapes = []

        for shape in formula.appliesToShape:

            shape_label = get_property_value(shape.label)

            applicable_shapes.append(
                shape_label if shape_label else shape.name
            )

        results.append({
            "name": label if label else name,
            "formula_text": formula_text,
            "formula_expression": formula_expression,
            "applies_to": applicable_shapes
        })

    return results


# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    ontology = load_ontology()

    print("\n--- GEOMETRIC SHAPES ---")

    for shape in get_shapes(ontology):
        print(shape)

    print("\n--- LEARNING MODULES ---")

    for module in get_learning_modules(ontology):
        print(module)

    print("\n--- GEOMETRIC FORMULAS ---")

    for formula in get_formulas(ontology):

        print("\nFormula:", formula["name"])
        print("Formula text:", formula["formula_text"])
        print("Formula expression:", formula["formula_expression"])
        print("Applies to:", ", ".join(formula["applies_to"]))
