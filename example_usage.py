"""
Example usage of the Clinker Optimization Model

This script demonstrates how to use the ClinkerOptimizationModel class
to solve the supply chain optimization problem.
"""

from clinker_optimization import ClinkerOptimizationModel

# ============================================================================
# CONFIGURATION
# ============================================================================

# Path to your Excel file containing all the data sheets
EXCEL_FILE = "clinker_data.xlsx"  # Update this path

# Output file for solution
OUTPUT_FILE = "clinker_solution.xlsx"

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    print("Starting Clinker Optimization Model...")
    print(f"Reading data from: {EXCEL_FILE}")
    
    try:
        # Step 1: Initialize and load data
        model = ClinkerOptimizationModel(EXCEL_FILE)
        
        # Step 2: Build the LP model
        model.build_model()
        
        # Step 3: Solve the model
        status = model.solve(verbose=True)
        
        # Step 4: Analyze results
        if status == 'Optimal':
            summary = model.get_solution_summary()
            
            print("\n" + "=" * 80)
            print("SOLUTION ANALYSIS")
            print("=" * 80)
            print(f"\nTotal Cost: ₹{summary['total_cost']:,.2f}")
            print(f"\nProduction Decisions: {len(summary['production'])}")
            print(f"Transport Decisions: {len(summary['transport'])}")
            print(f"Inventory Levels: {len(summary['inventory'])}")
            print(f"Unmet Demand Locations: {len(summary['unmet_demand'])}")
            
            if summary['unmet_demand']:
                print("\n[WARN] WARNING: Unmet demand detected at:")
                for (node, t), val in summary['unmet_demand'].items():
                    print(f"  - {node} at time {t}: {val:,.2f} units")
            else:
                print("\n[OK] All demand is satisfied!")
            
            # Step 5: Export solution
            model.export_solution_to_excel(OUTPUT_FILE)
            print(f"\n[OK] Solution exported to: {OUTPUT_FILE}")
            
        else:
            print(f"\n[WARN] Model could not be solved. Status: {status}")
            print("Please check:")
            print("  1. Data consistency in Excel file")
            print("  2. Constraint feasibility")
            print("  3. Model formulation")
    
    except FileNotFoundError:
        print(f"\n[ERROR] Excel file not found at '{EXCEL_FILE}'")
        print("Please update EXCEL_FILE path in this script.")
    
    except Exception as e:
        print(f"\n[ERROR] Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

