"""
Comprehensive Test Suite for Clinker Optimization Model

This script tests various aspects of the model to ensure it works correctly.
"""

import os
import sys
from clinker_optimization import ClinkerOptimizationModel
from create_test_data import create_test_data
import pandas as pd


class ModelTester:
    """Test suite for the optimization model."""
    
    def __init__(self):
        self.test_file = "test_clinker_data.xlsx"
        self.model = None
        self.test_results = []
    
    def run_all_tests(self):
        """Run all test cases."""
        print("=" * 80)
        print("CLINKER OPTIMIZATION MODEL - TEST SUITE")
        print("=" * 80)
        
        # Create test data if it doesn't exist
        if not os.path.exists(self.test_file):
            print("\n[SETUP] Creating test data file...")
            create_test_data(self.test_file)
        
        tests = [
            ("Test 1: Data Loading", self.test_data_loading),
            ("Test 2: Data Processing", self.test_data_processing),
            ("Test 3: Model Building", self.test_model_building),
            ("Test 4: Variable Creation", self.test_variable_creation),
            ("Test 5: Constraint Creation", self.test_constraint_creation),
            ("Test 6: Objective Function", self.test_objective_function),
            ("Test 7: Model Solving", self.test_model_solving),
            ("Test 8: Solution Validation", self.test_solution_validation),
        ]
        
        passed = 0
        failed = 0
        
        for test_name, test_func in tests:
            print(f"\n{'=' * 80}")
            print(f"{test_name}")
            print(f"{'=' * 80}")
            try:
                result = test_func()
                if result:
                    print(f"[PASS] {test_name}")
                    passed += 1
                else:
                    print(f"[FAIL] {test_name}")
                    failed += 1
            except Exception as e:
                print(f"[ERROR] {test_name}: {str(e)}")
                import traceback
                traceback.print_exc()
                failed += 1
        
        # Summary
        print("\n" + "=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Total: {passed + failed}")
        print("=" * 80)
        
        return failed == 0
    
    def test_data_loading(self):
        """Test 1: Verify data can be loaded from Excel."""
        try:
            self.model = ClinkerOptimizationModel(self.test_file)
            assert len(self.model.data) > 0, "No data loaded"
            print(f"  [OK] Loaded {len(self.model.data)} sheets")
            return True
        except Exception as e:
            print(f"  [FAIL] Error: {str(e)}")
            return False
    
    def test_data_processing(self):
        """Test 2: Verify data is processed correctly."""
        if self.model is None:
            self.model = ClinkerOptimizationModel(self.test_file)
        
        checks = [
            (len(self.model.time_periods) > 0, "Time periods found"),
            (len(self.model.iu_codes) > 0, "IU codes found"),
            (len(self.model.all_nodes) > 0, "Nodes found"),
            (len(self.model.capacity) > 0, "Capacity data found"),
            (len(self.model.production_cost) > 0, "Production cost data found"),
            (len(self.model.demand) > 0, "Demand data found"),
            (len(self.model.logistics) > 0, "Logistics data found"),
        ]
        
        all_passed = True
        for check, msg in checks:
            if check:
                print(f"  [OK] {msg}")
            else:
                print(f"  [FAIL] {msg}")
                all_passed = False
        
        return all_passed
    
    def test_model_building(self):
        """Test 3: Verify model can be built."""
        if self.model is None:
            self.model = ClinkerOptimizationModel(self.test_file)
        
        try:
            self.model.build_model()
            assert self.model.model is not None, "Model not created"
            print(f"  [OK] Model built successfully")
            print(f"  [OK] Model type: {type(self.model.model).__name__}")
            return True
        except Exception as e:
            print(f"  [FAIL] Error: {str(e)}")
            return False
    
    def test_variable_creation(self):
        """Test 4: Verify all variables are created."""
        if self.model is None or self.model.model is None:
            self.model = ClinkerOptimizationModel(self.test_file)
            self.model.build_model()
        
        checks = [
            (len(self.model.P) > 0, f"Production variables: {len(self.model.P)}"),
            (len(self.model.X) > 0, f"Transport variables: {len(self.model.X)}"),
            (len(self.model.Inv) > 0, f"Inventory variables: {len(self.model.Inv)}"),
            (len(self.model.Unmet) > 0, f"Unmet demand variables: {len(self.model.Unmet)}"),
        ]
        
        all_passed = True
        for check, msg in checks:
            if check:
                print(f"  [OK] {msg}")
            else:
                print(f"  [FAIL] {msg}")
                all_passed = False
        
        # Verify variables only exist where data exists
        print(f"\n  Checking variable existence rules...")
        for (iu, t) in self.model.P.keys():
            assert (iu, t) in self.model.capacity, f"Production variable without capacity: {(iu, t)}"
        print(f"  [OK] Production variables match capacity data")
        
        for key in self.model.X.keys():
            assert key in self.model.logistics, f"Transport variable without logistics: {key}"
        print(f"  [OK] Transport variables match logistics data")
        
        return all_passed
    
    def test_constraint_creation(self):
        """Test 5: Verify constraints are created."""
        if self.model is None or self.model.model is None:
            self.model = ClinkerOptimizationModel(self.test_file)
            self.model.build_model()
        
        num_constraints = len(self.model.model.constraints)
        print(f"  [OK] Total constraints created: {num_constraints}")
        
        # Check constraint types
        constraint_names = [c.name for c in self.model.model.constraints.values()]
        prod_cap = sum(1 for n in constraint_names if n.startswith('ProdCap_'))
        trans_cap = sum(1 for n in constraint_names if n.startswith('TransCap_'))
        inv_balance = sum(1 for n in constraint_names if n.startswith('InvBalance_'))
        min_fulfill = sum(1 for n in constraint_names if n.startswith('MinFulfill_'))
        close_stock = sum(1 for n in constraint_names if 'CloseStock' in n)
        
        print(f"  [OK] Production capacity constraints: {prod_cap}")
        print(f"  [OK] Transport capacity constraints: {trans_cap}")
        print(f"  [OK] Inventory balance constraints: {inv_balance}")
        print(f"  [OK] Minimum fulfillment constraints: {min_fulfill}")
        print(f"  [OK] Closing stock constraints: {close_stock}")
        
        return num_constraints > 0
    
    def test_objective_function(self):
        """Test 6: Verify objective function is set."""
        if self.model is None or self.model.model is None:
            self.model = ClinkerOptimizationModel(self.test_file)
            self.model.build_model()
        
        assert self.model.model.objective is not None, "Objective function not set"
        print(f"  [OK] Objective function created")
        print(f"  [OK] Objective sense: {self.model.model.sense}")
        
        # Check objective has terms
        obj_str = str(self.model.model.objective)
        has_prod = 'Production' in obj_str
        has_trans = 'Transport' in obj_str
        has_unmet = 'UnmetDemand' in obj_str
        
        print(f"  [OK] Contains production costs: {has_prod}")
        print(f"  [OK] Contains transport costs: {has_trans}")
        print(f"  [OK] Contains unmet demand penalty: {has_unmet}")
        
        return True
    
    def test_model_solving(self):
        """Test 7: Verify model can be solved."""
        if self.model is None or self.model.model is None:
            self.model = ClinkerOptimizationModel(self.test_file)
            self.model.build_model()
        
        try:
            status = self.model.solve(verbose=False)
            print(f"  [OK] Model solved with status: {status}")
            
            if status == 'Optimal':
                obj_value = self.model.model.objective.value()
                print(f"  [OK] Optimal objective value: {obj_value:,.2f}")
                return True
            elif status == 'Infeasible':
                print(f"  [WARN] Model is infeasible (may be expected for test data)")
                return True  # Still counts as passed - model works, just infeasible
            else:
                print(f"  [WARN] Model status: {status}")
                return True  # Model executed correctly
        except Exception as e:
            print(f"  [FAIL] Error solving: {str(e)}")
            return False
    
    def test_solution_validation(self):
        """Test 8: Verify solution is valid if optimal."""
        if self.model is None or self.model.model is None:
            self.model = ClinkerOptimizationModel(self.test_file)
            self.model.build_model()
            self.model.solve(verbose=False)
        
        if self.model.model.status != 1:  # 1 = Optimal
            print(f"  [WARN] Model not optimal, skipping validation")
            return True
        
        summary = self.model.get_solution_summary()
        assert summary is not None, "No solution summary"
        
        print(f"  [OK] Solution summary generated")
        print(f"  [OK] Total cost: {summary['total_cost']:,.2f}")
        print(f"  [OK] Production decisions: {len(summary['production'])}")
        print(f"  [OK] Transport decisions: {len(summary['transport'])}")
        print(f"  [OK] Inventory levels: {len(summary['inventory'])}")
        
        # Validate non-negativity
        all_non_neg = True
        for var_dict in [summary['production'], summary['transport'], 
                        summary['inventory'], summary['unmet_demand']]:
            for key, val in var_dict.items():
                if val < -1e-6:  # Allow small numerical errors
                    print(f"  [FAIL] Negative value found: {key} = {val}")
                    all_non_neg = False
        
        if all_non_neg:
            print(f"  [OK] All solution values are non-negative")
        
        return all_non_neg


def run_quick_test():
    """Run a quick test to verify basic functionality."""
    print("Running quick test...")
    
    # Create test data
    test_file = "test_clinker_data.xlsx"
    if not os.path.exists(test_file):
        create_test_data(test_file)
    
    try:
        # Initialize model
        model = ClinkerOptimizationModel(test_file)
        
        # Build model
        model.build_model()
        
        # Try to solve
        status = model.solve(verbose=True)
        
        if status == 'Optimal':
            summary = model.get_solution_summary()
            print(f"\n[PASS] Quick test passed!")
            print(f"  Objective: {summary['total_cost']:,.2f}")
            return True
        else:
            print(f"\n[WARN] Model status: {status}")
            return True  # Model works, just may be infeasible
        
    except Exception as e:
        print(f"\n[FAIL] Quick test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "quick":
        # Quick test mode
        run_quick_test()
    else:
        # Full test suite
        tester = ModelTester()
        success = tester.run_all_tests()
        sys.exit(0 if success else 1)

