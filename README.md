# Clinker Supply Chain Optimization Model

A comprehensive Linear Programming (LP) optimization model for multi-period supply chain network flow and inventory optimization using PuLP.

## 🚀 Features

- **Multi-Period Optimization**: Optimize production, transportation, and inventory across multiple time periods
- **Network Flow**: Handle complex supply chain networks with Industrial Units (IU) and Distribution Hubs (GU)
- **Dataset-Driven**: All parameters loaded from Excel - no hardcoding
- **Professional Web Interface**: Clean, modern Streamlit-based frontend
- **Comprehensive Results**: Detailed solution analysis with charts and exports

## 📋 Requirements

- Python 3.8+
- Required packages (see `requirements.txt`)

## 🛠️ Installation

1. **Clone or download this repository**

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## 💻 Usage

### Option 1: Web Interface (Recommended)

Launch the Streamlit web interface:

```bash
streamlit run app.py
```

Then open your browser to `http://localhost:8501`

**Features:**
- 📁 Upload Excel file via drag-and-drop
- 📊 View data overview and summary
- ⚡ Run optimization with progress tracking
- 📈 Interactive results with charts
- 📥 Download solutions as Excel or CSV

### Option 2: Command Line

**Using test data:**
```bash
python clinker_optimization.py
```

**Using your own data:**
1. Place your Excel file in the project directory
2. Update the file path in `example_usage.py`
3. Run:
   ```bash
   python example_usage.py
   ```

### Option 3: Python API

```python
from clinker_optimization import ClinkerOptimizationModel

# Initialize model
model = ClinkerOptimizationModel("your_data.xlsx")

# Build model
model.build_model()

# Solve
status = model.solve()

# Get results
if status == 'Optimal':
    summary = model.get_solution_summary()
    print(f"Total Cost: {summary['total_cost']:,.2f}")
    
    # Export to Excel
    model.export_solution_to_excel("solution.xlsx")
```

## 📊 Excel File Format

Your Excel file must contain these sheets (exact names):

1. **ClinkerCapacity**: Production capacity by IU and time period
2. **ProductionCost**: Production costs by IU and time period
3. **ClinkerDemand**: Demand by node (IU/GU) and time period
4. **IUGUOpeningStock**: Opening inventory at t=0
5. **IUGUClosingStock**: Minimum/maximum closing stock requirements
6. **LogisticsIUGU**: Transport routes with costs and multipliers
7. **IUGUConstraint**: Transport capacity constraints
8. **IUGUType**: Node type declarations (IU or GU)

See `create_test_data.py` for example data structure.

## 🎯 Model Components

### Decision Variables
- **Production**: `P[iu, t]` - Production quantity at IU i in time t
- **Transport**: `X[from_iu, to_iugu, mode, t]` - Transported quantity
- **Inventory**: `Inv[node, t]` - Inventory at node n in time t
- **Unmet Demand**: `Unmet[node, t]` - Unmet demand at demand nodes

### Constraints
- Production capacity limits
- Transport capacity limits
- Inventory balance equations
- Minimum fulfillment requirements
- Closing stock bounds

### Objective
Minimize total cost:
- Production costs
- Transport costs (freight + handling)
- Large penalty for unmet demand

## 📈 Output

The model generates:
- **Solution Summary**: Key metrics and statistics
- **Production Plan**: Production quantities by IU and period
- **Transport Plan**: Shipping quantities by route and period
- **Inventory Levels**: Inventory at each node over time
- **Unmet Demand**: Locations with unmet demand (if any)
- **Excel Export**: Complete solution in Excel format

## 🧪 Testing

Run the test suite:
```bash
python test_model.py
```

Or quick test:
```bash
python test_model.py quick
```

## 📁 Project Structure

```
clinker-ui/
├── app.py                      # Streamlit web interface
├── clinker_optimization.py     # Main optimization model
├── create_test_data.py         # Test data generator
├── example_usage.py            # Example usage script
├── test_model.py               # Test suite
├── requirements.txt            # Python dependencies
├── README.md                   # This file
└── HOW_TO_RUN.md              # Detailed usage guide
```

## 🔧 Troubleshooting

### Model is Infeasible
- Check that total capacity ≥ total demand
- Verify transport routes exist for required flows
- Review closing stock requirements
- Use the diagnostic function: `model.diagnose_infeasibility()`

### Import Errors
```bash
pip install -r requirements.txt
```

### Excel File Not Found
- Ensure file path is correct
- Check file is in the project directory
- Verify file has `.xlsx` extension

## 📝 License

This project is provided as-is for operations research and optimization purposes.

## 👥 Support

For issues or questions:
1. Check `HOW_TO_RUN.md` for detailed instructions
2. Review `TESTING_GUIDE.md` for testing help
3. Examine test data in `create_test_data.py` for format examples

---

**Built with**: Python, PuLP, Streamlit, Plotly, Pandas

