
from dashboard.data import (
    get_filter_options,
    get_filtered_dashboard_data
)

print("=" * 50)
print("DYNAMIC FILTER TEST")
print("=" * 50)

# Test dropdown options
options = get_filter_options()

print("\nFILTER OPTIONS")
print("Financial years:", len(options["years"]))
print("States:", len(options["states"]))
print("Industries:", len(options["industries"]))

# Test complete dataset
data = get_filtered_dashboard_data()

print("\nUNFILTERED OVERVIEW")
print(data["overview"].to_string(index=False))

# Test selected filters
filters = {
    "financial_year": "2024-25",
    "state": "Maharashtra",
    "industry": None,
    "status": None
}

filtered_data = get_filtered_dashboard_data(filters)

print("\nFILTERED OVERVIEW")
print(filtered_data["overview"].to_string(index=False))

print("\nFILTERED YEARLY DATA")
print(filtered_data["yearly"].to_string(index=False))

print("\nTEST COMPLETED")
