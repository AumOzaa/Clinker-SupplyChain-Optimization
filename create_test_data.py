"""
Test Data Generator for Clinker Optimization Model

This script creates a sample Excel file with test data to validate the model.
"""

import pandas as pd
import numpy as np

def create_test_data(output_file="test_clinker_data.xlsx"):
    """Create a test Excel file with all required sheets."""
    
    print("Creating test data file...")
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        
        # 1. ClinkerCapacity - Increased capacity to ensure feasibility
        capacity_data = {
            'IU CODE': ['IU_001', 'IU_002', 'IU_003', 'IU_004', 'IU_005'],
            'TIME PERIOD': [1, 1, 1, 1, 1],
            'CAPACITY': [400000, 350000, 450000, 380000, 320000]  # Increased
        }
        pd.DataFrame(capacity_data).to_excel(writer, sheet_name='ClinkerCapacity', index=False)
        print("  [OK] Created ClinkerCapacity sheet")
        
        # 2. ProductionCost
        prod_cost_data = {
            'IU CODE': ['IU_001', 'IU_002', 'IU_003', 'IU_004', 'IU_005'],
            'TIME PERIOD': [1, 1, 1, 1, 1],
            'PRODUCTION COST': [1500, 1600, 1400, 1550, 1650]
        }
        pd.DataFrame(prod_cost_data).to_excel(writer, sheet_name='ProductionCost', index=False)
        print("  [OK] Created ProductionCost sheet")
        
        # 3. ClinkerDemand - Reduced demand to ensure feasibility
        demand_data = {
            'IUGU CODE': ['GU_001', 'GU_002', 'GU_003', 'IU_003', 'IU_005'],
            'TIME PERIOD': [1, 1, 1, 1, 1],
            'DEMAND': [80000, 120000, 60000, 150000, 130000],  # Reduced
            'MIN FULFILLMENT (%)': [90, 95, 85, None, None]
        }
        pd.DataFrame(demand_data).to_excel(writer, sheet_name='ClinkerDemand', index=False)
        print("  [OK] Created ClinkerDemand sheet")
        
        # 4. IUGUOpeningStock
        opening_stock_data = {
            'IUGU CODE': ['IU_001', 'IU_002', 'IU_003', 'IU_004', 'IU_005', 
                         'GU_001', 'GU_002', 'GU_003'],
            'OPENING STOCK': [50000, 40000, 60000, 45000, 35000, 
                            10000, 15000, 8000]
        }
        pd.DataFrame(opening_stock_data).to_excel(writer, sheet_name='IUGUOpeningStock', index=False)
        print("  [OK] Created IUGUOpeningStock sheet")
        
        # 5. IUGUClosingStock - More reasonable closing stock requirements
        closing_stock_data = {
            'IUGU CODE': ['IU_001', 'IU_002', 'GU_001', 'GU_002'],
            'TIME PERIOD': [1, 1, 1, 1],
            'MIN CLOSE STOCK': [30000, 25000, 3000, 5000],  # Reduced
            'MAX CLOSE STOCK': [150000, 120000, 40000, 50000]  # Increased max
        }
        pd.DataFrame(closing_stock_data).to_excel(writer, sheet_name='IUGUClosingStock', index=False)
        print("  [OK] Created IUGUClosingStock sheet")
        
        # 6. LogisticsIUGU - More routes available
        logistics_data = {
            'FROM IU CODE': ['IU_001', 'IU_001', 'IU_002', 'IU_002', 'IU_003', 
                            'IU_003', 'IU_004', 'IU_004', 'IU_005', 'IU_005', 'IU_001'],
            'TO IUGU CODE': ['IU_001', 'GU_001', 'IU_002', 'GU_002', 'IU_003',
                            'GU_003', 'GU_001', 'GU_002', 'GU_002', 'GU_003', 'GU_001'],
            'TRANSPORT CODE': ['T1', 'T1', 'T1', 'T1', 'T1', 'T1', 'T1', 'T1', 'T1', 'T1', 'T2'],
            'TIME PERIOD': [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            'FREIGHT COST': [0, 500, 0, 600, 0, 550, 700, 650, 600, 580, 450],
            'HANDLING COST': [0, 50, 0, 60, 0, 55, 70, 65, 60, 58, 45],
            'QUANTITY MULTIPLIER': [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.95]
        }
        pd.DataFrame(logistics_data).to_excel(writer, sheet_name='LogisticsIUGU', index=False)
        print("  [OK] Created LogisticsIUGU sheet")
        
        # 7. IUGUConstraint - Less restrictive constraints
        constraint_data = {
            'IU CODE': ['IU_001', 'IU_002', 'IU_003', None, None],
            'TRANSPORT CODE': ['T2', 'T2', 'T2', None, None],
            'IUGU CODE': [None, None, None, None, None],  # Removed the E=0 constraint
            'TIME PERIOD': [1, 1, 1, 1, 1],
            'BOUND TYPEID': ['L', 'L', 'L', 'L', 'L'],  # Changed E to L
            'VALUE TYPEID': ['C', 'C', 'C', 'C', 'C'],
            'Value': [200000, 150000, 180000, 600000, 800000]  # Increased limits
        }
        pd.DataFrame(constraint_data).to_excel(writer, sheet_name='IUGUConstraint', index=False)
        print("  [OK] Created IUGUConstraint sheet")
        
        # 8. IUGUType
        type_data = {
            'IUGU CODE': ['IU_001', 'IU_002', 'IU_003', 'IU_004', 'IU_005',
                         'GU_001', 'GU_002', 'GU_003'],
            'PLANT TYPE': ['IU', 'IU', 'IU', 'IU', 'IU', 'GU', 'GU', 'GU']
        }
        pd.DataFrame(type_data).to_excel(writer, sheet_name='IUGUType', index=False)
        print("  [OK] Created IUGUType sheet")
    
    print(f"\n[OK] Test data file created: {output_file}")
    print(f"  Total sheets: 8")
    return output_file


if __name__ == "__main__":
    create_test_data()

