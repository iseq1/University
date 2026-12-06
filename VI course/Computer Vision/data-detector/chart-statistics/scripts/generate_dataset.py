from chart_statistics.dataset.generator import generate_dataset
from chart_statistics.dataset.validation import validate_labels
if __name__ == "__main__":
    print(generate_dataset("data/dataset")); print(validate_labels("data/dataset"))
