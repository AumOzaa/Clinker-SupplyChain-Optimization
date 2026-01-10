"""
Multi-Period Supply Chain Network Flow + Inventory Optimization Model
Using PuLP for Linear Programming

This model optimizes clinker production, transportation, and inventory
across Industrial Units (IU) and Distribution Hubs (GU) over multiple time periods.
"""

import pandas as pd
import pulp
from collections import defaultdict
import warnings
import sys
import os
warnings.filterwarnings('ignore')


class ClinkerOptimizationModel:
    """
    Main class for building and solving the clinker optimization model.
    """
    
    def __init__(self, excel_file_path):
        """
        Initialize the model by reading all data from Excel.
        
        Args:
            excel_file_path: Path to the Excel file containing all data sheets
        """
        self.excel_file_path = excel_file_path
        self.data = {}
        self.model = None
        
        # Data structures for parameters
        self.iu_codes = set()
        self.gu_codes = set()
        self.all_nodes = set()
        self.time_periods = set()
        self.transport_modes = set()
        
        # Parameters dictionaries
        self.capacity = {}  # (iu_code, time_period) -> capacity
        self.production_cost = {}  # (iu_code, time_period) -> cost
        self.demand = {}  # (iugu_code, time_period) -> demand
        self.min_fulfillment = {}  # (iugu_code, time_period) -> min fulfillment %
        self.opening_stock = {}  # iugu_code -> opening stock
        self.closing_stock_min = {}  # (iugu_code, time_period) -> min closing stock
        self.closing_stock_max = {}  # (iugu_code, time_period) -> max closing stock
        self.logistics = {}  # (from_iu, to_iugu, transport_code, time_period) -> (freight_cost, handling_cost, multiplier)
        self.transport_capacity = {}  # (from_iu, to_iugu, transport_code, time_period) -> capacity (if exists)
        self.transport_constraints = []  # List of constraint dictionaries
        self.node_types = {}  # iugu_code -> 'IU' or 'GU'
        self.holding_cost = {}  # (iugu_code, time_period) -> holding cost
        
        # Decision variables (will be created during model building)
        self.P = {}  # Production: (iu_code, time_period)
        self.X = {}  # Transport: (from_iu, to_iugu, transport_code, time_period)
        self.K = {}  # Transport multiplier units (integer): (from_iu, to_iugu, transport_code, time_period)
        self.Inv = {}  # Inventory: (iugu_code, time_period)
        self.Unmet = {}  # Unmet demand: (iugu_code, time_period)
        
        print("=" * 80)
        print("CLINKER OPTIMIZATION MODEL - INITIALIZATION")
        print("=" * 80)
        self._load_data()
        self._process_data()
        self._validate_data()
        
    def _safe_int_convert(self, value, field_name="value"):
        """Safely convert a value to integer, handling strings and numeric types."""
        if pd.isna(value):
            raise ValueError(f"Missing value for {field_name}")
        
        # If already numeric, convert directly
        if isinstance(value, (int, float)):
            return int(value)
        
        # If string, strip and convert
        if isinstance(value, str):
            value = value.strip()
            if value == '':
                raise ValueError(f"Empty string for {field_name}")
            try:
                # Try to convert string to float first (handles "1.0" -> 1)
                return int(float(value))
            except ValueError:
                raise ValueError(f"Cannot convert '{value}' to integer for {field_name}")
        
        # Last resort: try direct conversion
        try:
            return int(value)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Cannot convert {type(value).__name__} '{value}' to integer for {field_name}: {str(e)}")
    
    def _load_data(self):
        """Load all sheets from Excel file."""
        print("\n[STEP 1] Loading data from Excel...")
        
        try:
            excel_file = pd.ExcelFile(self.excel_file_path)
            sheet_names = excel_file.sheet_names
            print(f"Found sheets: {', '.join(sheet_names)}")
            
            for sheet_name in sheet_names:
                df = pd.read_excel(self.excel_file_path, sheet_name=sheet_name)
                
                # Try to convert TIME PERIOD column to numeric if it exists
                if 'TIME PERIOD' in df.columns:
                    # Convert to numeric, coercing errors (non-numeric becomes NaN)
                    df['TIME PERIOD'] = pd.to_numeric(df['TIME PERIOD'], errors='coerce')
                    # Check for any NaN values that couldn't be converted
                    if df['TIME PERIOD'].isna().any():
                        nan_rows = df[df['TIME PERIOD'].isna()].index.tolist()
                        raise ValueError(f"Sheet '{sheet_name}' has non-numeric TIME PERIOD values at rows: {[r+2 for r in nan_rows]} (Excel row numbers)")
                
                self.data[sheet_name] = df
                print(f"  [OK] Loaded '{sheet_name}': {len(self.data[sheet_name])} rows")
                
        except Exception as e:
            raise Exception(f"Error loading Excel file: {str(e)}")
    
    def _process_data(self):
        """Process each sheet and extract parameters."""
        print("\n[STEP 2] Processing data sheets...")
        
        # Process ClinkerCapacity
        if 'ClinkerCapacity' in self.data:
            df = self.data['ClinkerCapacity']
            for idx, row in df.iterrows():
                try:
                    iu_code = str(row['IU CODE']).strip()
                    time_period = self._safe_int_convert(row['TIME PERIOD'], f"TIME PERIOD (row {idx+2} in ClinkerCapacity)")
                    capacity_val = float(row['CAPACITY'])
                    
                    self.iu_codes.add(iu_code)
                    self.all_nodes.add(iu_code)
                    self.time_periods.add(time_period)
                    self.capacity[(iu_code, time_period)] = capacity_val
                except (ValueError, KeyError) as e:
                    raise Exception(f"Error processing ClinkerCapacity sheet at row {idx+2}: {str(e)}")
            print(f"  [OK] Processed ClinkerCapacity: {len(self.capacity)} entries")
        
        # Process ProductionCost
        if 'ProductionCost' in self.data:
            df = self.data['ProductionCost']
            for idx, row in df.iterrows():
                try:
                    iu_code = str(row['IU CODE']).strip()
                    time_period = self._safe_int_convert(row['TIME PERIOD'], f"TIME PERIOD (row {idx+2} in ProductionCost)")
                    cost = float(row['PRODUCTION COST'])
                    
                    self.production_cost[(iu_code, time_period)] = cost
                except (ValueError, KeyError) as e:
                    raise Exception(f"Error processing ProductionCost sheet at row {idx+2}: {str(e)}")
            print(f"  [OK] Processed ProductionCost: {len(self.production_cost)} entries")
        
        # Process ClinkerDemand
        if 'ClinkerDemand' in self.data:
            df = self.data['ClinkerDemand']
            for idx, row in df.iterrows():
                try:
                    iugu_code = str(row['IUGU CODE']).strip()
                    time_period = self._safe_int_convert(row['TIME PERIOD'], f"TIME PERIOD (row {idx+2} in ClinkerDemand)")
                    demand_val = float(row['DEMAND'])
                    min_fulfill = row.get('MIN FULFILLMENT (%)', None)
                    
                    self.all_nodes.add(iugu_code)
                    self.time_periods.add(time_period)
                    self.demand[(iugu_code, time_period)] = demand_val
                    
                    if pd.notna(min_fulfill):
                        self.min_fulfillment[(iugu_code, time_period)] = float(min_fulfill)
                except (ValueError, KeyError) as e:
                    raise Exception(f"Error processing ClinkerDemand sheet at row {idx+2}: {str(e)}")
            print(f"  [OK] Processed ClinkerDemand: {len(self.demand)} entries")
        
        # Process IUGUOpeningStock
        if 'IUGUOpeningStock' in self.data:
            df = self.data['IUGUOpeningStock']
            for _, row in df.iterrows():
                iugu_code = str(row['IUGU CODE']).strip()
                opening_stock_val = float(row['OPENING STOCK'])
                
                self.all_nodes.add(iugu_code)
                self.opening_stock[iugu_code] = opening_stock_val
            print(f"  [OK] Processed IUGUOpeningStock: {len(self.opening_stock)} entries")
        
        # Process IUGUClosingStock
        if 'IUGUClosingStock' in self.data:
            df = self.data['IUGUClosingStock']
            for idx, row in df.iterrows():
                try:
                    iugu_code = str(row['IUGU CODE']).strip()
                    time_period = self._safe_int_convert(row['TIME PERIOD'], f"TIME PERIOD (row {idx+2} in IUGUClosingStock)")
                    min_close = row.get('MIN CLOSE STOCK', None)
                    max_close = row.get('MAX CLOSE STOCK', None)
                    
                    if pd.notna(min_close):
                        self.closing_stock_min[(iugu_code, time_period)] = float(min_close)
                    if pd.notna(max_close):
                        self.closing_stock_max[(iugu_code, time_period)] = float(max_close)
                except (ValueError, KeyError) as e:
                    raise Exception(f"Error processing IUGUClosingStock sheet at row {idx+2}: {str(e)}")
            print(f"  [OK] Processed IUGUClosingStock: {len(self.closing_stock_min)} min, {len(self.closing_stock_max)} max entries")
        
        # Process LogisticsIUGU
        if 'LogisticsIUGU' in self.data:
            df = self.data['LogisticsIUGU']
            for idx, row in df.iterrows():
                try:
                    from_iu = str(row['FROM IU CODE']).strip()
                    to_iugu = str(row['TO IUGU CODE']).strip()
                    transport_code = str(row['TRANSPORT CODE']).strip()
                    time_period = self._safe_int_convert(row['TIME PERIOD'], f"TIME PERIOD (row {idx+2} in LogisticsIUGU)")
                    freight_cost = float(row['FREIGHT COST'])
                    handling_cost = float(row.get('HANDLING COST', 0))
                    multiplier = float(row.get('QUANTITY MULTIPLIER', 1.0))
                    
                    self.transport_modes.add(transport_code)
                    self.all_nodes.add(from_iu)
                    self.all_nodes.add(to_iugu)
                    
                    self.logistics[(from_iu, to_iugu, transport_code, time_period)] = (
                        freight_cost, handling_cost, multiplier
                    )
                except (ValueError, KeyError) as e:
                    raise Exception(f"Error processing LogisticsIUGU sheet at row {idx+2}: {str(e)}")
            print(f"  [OK] Processed LogisticsIUGU: {len(self.logistics)} transport routes")
        
        # Process IUGUConstraint
        if 'IUGUConstraint' in self.data:
            df = self.data['IUGUConstraint']
            for idx, row in df.iterrows():
                try:
                    constraint = {
                        'iu_code': str(row['IU CODE']).strip() if pd.notna(row['IU CODE']) else None,
                        'transport_code': str(row['TRANSPORT CODE']).strip() if pd.notna(row['TRANSPORT CODE']) else None,
                        'iugu_code': str(row['IUGU CODE']).strip() if pd.notna(row['IUGU CODE']) else None,
                        'time_period': self._safe_int_convert(row['TIME PERIOD'], f"TIME PERIOD (row {idx+2} in IUGUConstraint)"),
                        'bound_type': str(row['BOUND TYPEID']).strip(),  # L, E, or G
                        'value_type': str(row['VALUE TYPEID']).strip(),  # C for capacity
                        'value': float(row['Value'])
                    }
                    self.transport_constraints.append(constraint)
                except (ValueError, KeyError) as e:
                    raise Exception(f"Error processing IUGUConstraint sheet at row {idx+2}: {str(e)}")
            print(f"  [OK] Processed IUGUConstraint: {len(self.transport_constraints)} constraints")
        
        # Process IUGUType
        if 'IUGUType' in self.data:
            df = self.data['IUGUType']
            for _, row in df.iterrows():
                iugu_code = str(row['IUGU CODE']).strip()
                plant_type = str(row['PLANT TYPE']).strip()
                
                self.node_types[iugu_code] = plant_type
                if plant_type == 'GU':
                    self.gu_codes.add(iugu_code)
                elif plant_type == 'IU':
                    self.iu_codes.add(iugu_code)
            print(f"  [OK] Processed IUGUType: {len(self.node_types)} node types")
        
        # Process HoldingCost (if available)
        if 'HoldingCost' in self.data:
            df = self.data['HoldingCost']
            for idx, row in df.iterrows():
                try:
                    iugu_code = str(row['IUGU CODE']).strip()
                    time_period = self._safe_int_convert(row['TIME PERIOD'], f"TIME PERIOD (row {idx+2} in HoldingCost)")
                    holding_cost_val = float(row['HOLDING COST'])
                    
                    self.holding_cost[(iugu_code, time_period)] = holding_cost_val
                except (ValueError, KeyError) as e:
                    raise Exception(f"Error processing HoldingCost sheet at row {idx+2}: {str(e)}")
            print(f"  [OK] Processed HoldingCost: {len(self.holding_cost)} entries")
        
        # Infer node types for nodes not explicitly listed
        for node in self.all_nodes:
            if node not in self.node_types:
                if node.startswith('IU_'):
                    self.node_types[node] = 'IU'
                    self.iu_codes.add(node)
                elif node.startswith('GU_'):
                    self.node_types[node] = 'GU'
                    self.gu_codes.add(node)
    
    def _normalize_time_period_keys(self):
        """Normalize time period keys in all dictionaries to ensure they are integers."""
        # Normalize capacity dictionary
        normalized_capacity = {}
        for (key1, key2), value in self.capacity.items():
            if isinstance(key2, str):
                key2 = int(float(key2.strip()))
            normalized_capacity[(key1, int(key2))] = value
        self.capacity = normalized_capacity
        
        # Normalize production_cost dictionary
        normalized_prod_cost = {}
        for (key1, key2), value in self.production_cost.items():
            if isinstance(key2, str):
                key2 = int(float(key2.strip()))
            normalized_prod_cost[(key1, int(key2))] = value
        self.production_cost = normalized_prod_cost
        
        # Normalize demand dictionary
        normalized_demand = {}
        for (key1, key2), value in self.demand.items():
            if isinstance(key2, str):
                key2 = int(float(key2.strip()))
            normalized_demand[(key1, int(key2))] = value
        self.demand = normalized_demand
        
        # Normalize min_fulfillment dictionary
        normalized_min_fulfill = {}
        for (key1, key2), value in self.min_fulfillment.items():
            if isinstance(key2, str):
                key2 = int(float(key2.strip()))
            normalized_min_fulfill[(key1, int(key2))] = value
        self.min_fulfillment = normalized_min_fulfill
        
        # Normalize closing_stock_min dictionary
        normalized_closing_min = {}
        for (key1, key2), value in self.closing_stock_min.items():
            if isinstance(key2, str):
                key2 = int(float(key2.strip()))
            normalized_closing_min[(key1, int(key2))] = value
        self.closing_stock_min = normalized_closing_min
        
        # Normalize closing_stock_max dictionary
        normalized_closing_max = {}
        for (key1, key2), value in self.closing_stock_max.items():
            if isinstance(key2, str):
                key2 = int(float(key2.strip()))
            normalized_closing_max[(key1, int(key2))] = value
        self.closing_stock_max = normalized_closing_max
        
        # Normalize logistics dictionary
        normalized_logistics = {}
        for (key1, key2, key3, key4), value in self.logistics.items():
            if isinstance(key4, str):
                key4 = int(float(key4.strip()))
            normalized_logistics[(key1, key2, key3, int(key4))] = value
        self.logistics = normalized_logistics
        
        # Normalize holding_cost dictionary
        normalized_holding_cost = {}
        for (key1, key2), value in self.holding_cost.items():
            if isinstance(key2, str):
                key2 = int(float(key2.strip()))
            normalized_holding_cost[(key1, int(key2))] = value
        self.holding_cost = normalized_holding_cost
        
        # Normalize transport_constraints
        for constraint in self.transport_constraints:
            if isinstance(constraint['time_period'], str):
                constraint['time_period'] = int(float(constraint['time_period'].strip()))
            else:
                constraint['time_period'] = int(constraint['time_period'])
    
    def _validate_data(self):
        """Perform sanity checks on the loaded data."""
        print("\n[STEP 3] Validating data...")
        
        # Ensure all time periods are integers (normalize any that might be strings)
        normalized_periods = set()
        for t in self.time_periods:
            if isinstance(t, str):
                try:
                    normalized_periods.add(int(float(t.strip())))
                except (ValueError, AttributeError):
                    raise ValueError(f"Invalid time period value: {t} (type: {type(t).__name__})")
            elif isinstance(t, (int, float)):
                normalized_periods.add(int(t))
            else:
                raise ValueError(f"Invalid time period value: {t} (type: {type(t).__name__})")
        
        # Update time_periods set with normalized values
        self.time_periods = normalized_periods
        
        # Normalize all dictionary keys that use time_period
        # This is a safety measure - in theory they should already be integers
        self._normalize_time_period_keys()
        
        # Check that we have at least some data
        assert len(self.time_periods) > 0, "No time periods found!"
        assert len(self.iu_codes) > 0, "No IU codes found!"
        
        # Check that production costs exist for all capacity entries
        missing_costs = set(self.capacity.keys()) - set(self.production_cost.keys())
        if missing_costs:
            print(f"  [WARN] Warning: {len(missing_costs)} capacity entries without production cost")
        
        # Check that demands are only at GU nodes (or IU nodes if specified)
        for (iugu_code, t), demand_val in self.demand.items():
            node_type = self.node_types.get(iugu_code, 'UNKNOWN')
            if node_type not in ['GU', 'IU']:
                print(f"  [WARN] Warning: Demand at {iugu_code} (type: {node_type})")
        
        # Check that opening stocks exist for nodes with closing stock constraints
        closing_stock_nodes = set([k[0] for k in self.closing_stock_min.keys()] + 
                                  [k[0] for k in self.closing_stock_max.keys()])
        missing_opening = closing_stock_nodes - set(self.opening_stock.keys())
        if missing_opening:
            print(f"  [WARN] Warning: {len(missing_opening)} nodes with closing stock but no opening stock")
        
        print(f"  [OK] Validation complete")
        print(f"\n  Summary:")
        print(f"    - Time periods: {sorted(self.time_periods)}")
        print(f"    - IU nodes: {len(self.iu_codes)}")
        print(f"    - GU nodes: {len(self.gu_codes)}")
        print(f"    - Total nodes: {len(self.all_nodes)}")
        print(f"    - Transport modes: {sorted(self.transport_modes)}")
    
    def build_model(self):
        """Build the complete LP model with all variables, constraints, and objective."""
        print("\n" + "=" * 80)
        print("BUILDING LP MODEL")
        print("=" * 80)
        
        # Initialize PuLP model
        self.model = pulp.LpProblem("Clinker_Supply_Chain_Optimization", pulp.LpMinimize)
        
        print("\n[STEP 4] Creating decision variables...")
        self._create_variables()
        
        print("\n[STEP 5] Adding constraints...")
        self._add_constraints()
        
        print("\n[STEP 6] Setting objective function...")
        self._set_objective()
        
        print("\n" + "=" * 80)
        print("MODEL BUILDING COMPLETE")
        print("=" * 80)
        print(f"  Total variables: {len(self.model.variables())}")
        print(f"  Total constraints: {len(self.model.constraints)}")
        
    def _create_variables(self):
        """Create all decision variables."""
        
        # Production variables: P[iu_code, time_period]
        # Only create where capacity exists
        self.P = pulp.LpVariable.dicts(
            "Production",
            [(iu, t) for (iu, t) in self.capacity.keys()], # The maximum capacity of the IU at time periodd t
            lowBound=0,
            cat='Continuous'
        )
        print(f"  [OK] Created {len(self.P)} production variables")
        
        # Transport variables: X[from_iu, to_iugu, transport_code, time_period]
        # Only create where logistics data exists
        self.X = pulp.LpVariable.dicts(
            "Transport",
            list(self.logistics.keys()),
            lowBound=0,
            cat='Continuous'
        )
        print(f"  [OK] Created {len(self.X)} transport variables")
        
        # Transport multiplier unit variables: K[from_iu, to_iugu, transport_code, time_period]
        # Integer variables representing number of multiplier units
        # X[route] = multiplier[route] * K[route], where K is integer
        self.K = pulp.LpVariable.dicts(
            "TransportUnits",
            list(self.logistics.keys()),
            lowBound=0,
            cat='Integer'
        )
        print(f"  [OK] Created {len(self.K)} transport unit variables (integer)")
        
        # Inventory variables: Inv[iugu_code, time_period]
        # Create for all nodes and all time periods
        inventory_keys = [(node, t) for node in self.all_nodes for t in sorted(self.time_periods)]
        self.Inv = pulp.LpVariable.dicts(
            "Inventory",
            inventory_keys,
            lowBound=0,
            cat='Continuous'
        )
        print(f"  [OK] Created {len(self.Inv)} inventory variables")
        
        # Unmet demand variables: Unmet[iugu_code, time_period]
        # Only create where demand exists
        self.Unmet = pulp.LpVariable.dicts(
            "UnmetDemand",
            list(self.demand.keys()),
            lowBound=0,
            cat='Continuous'
        )
        print(f"  [OK] Created {len(self.Unmet)} unmet demand variables")
    
    def _add_constraints(self):
        """Add all constraints to the model."""
        
        # 0. Transport quantity multiplier constraints
        # Ensure X[route] = multiplier[route] * K[route], where K is integer
        # This makes transport quantities integer multiples of the multiplier
        constraint_count = 0
        for route_key in self.logistics.keys():
            from_iu, to_iugu, trans_code, t = route_key
            multiplier = self.logistics[route_key][2]  # Get multiplier from logistics data
            # Constraint: X = multiplier * K
            self.model += self.X[route_key] == multiplier * self.K[route_key], \
                         f"TransportMultiplier_{from_iu}_{to_iugu}_{trans_code}_{t}"
            constraint_count += 1
        print(f"  [OK] Added {constraint_count} transport multiplier constraints")
        
        # 1. Production capacity constraints
        constraint_count = 0
        for (iu, t), cap in self.capacity.items():
            if (iu, t) in self.P:
                self.model += self.P[(iu, t)] <= cap, f"ProdCap_{iu}_{t}"
                constraint_count += 1
        print(f"  [OK] Added {constraint_count} production capacity constraints")
        
        # 2. Transport capacity constraints (from IUGUConstraint sheet)
        constraint_count = 0
        for idx, constraint in enumerate(self.transport_constraints):
            iu_code = constraint['iu_code']
            transport_code = constraint['transport_code']
            iugu_code = constraint['iugu_code']
            time_period = constraint['time_period']
            bound_type = constraint['bound_type']
            value = constraint['value']
            
            # Find matching transport variables
            matching_vars = []
            for (from_iu, to_iugu, trans_code, t) in self.X.keys():
                match = True
                if iu_code and from_iu != iu_code:
                    match = False
                if transport_code and trans_code != transport_code:
                    match = False
                if iugu_code and to_iugu != iugu_code:
                    match = False
                if t != time_period:
                    match = False
                
                if match:
                    matching_vars.append(self.X[(from_iu, to_iugu, trans_code, t)])
            
            if matching_vars:
                total_transport = pulp.lpSum(matching_vars)
                # Create constraint name (handle None values and make unique with index)
                iu_str = iu_code if iu_code else "ALL"
                trans_str = transport_code if transport_code else "ALL"
                iugu_str = iugu_code if iugu_code else "ALL"
                
                if bound_type == 'L':  # Less than or equal
                    self.model += total_transport <= value, f"TransCap_L_{iu_str}_{trans_str}_{iugu_str}_{time_period}_{idx}"
                elif bound_type == 'E':  # Equal
                    self.model += total_transport == value, f"TransCap_E_{iu_str}_{trans_str}_{iugu_str}_{time_period}_{idx}"
                elif bound_type == 'G':  # Greater than or equal
                    self.model += total_transport >= value, f"TransCap_G_{iu_str}_{trans_str}_{iugu_str}_{time_period}_{idx}"
                constraint_count += 1
        
        print(f"  [OK] Added {constraint_count} transport capacity constraints")
        
        # 3. Inventory balance constraints (heart of the model)
        constraint_count = 0
        sorted_periods = sorted(self.time_periods)
        
        for node in self.all_nodes:
            for t in sorted_periods:
                # Left side: Inventory at node n at time t
                inv_var = self.Inv[(node, t)]
                
                # Right side components
                rhs_terms = []
                
                # Opening inventory (only for first period)
                if t == sorted_periods[0]:
                    opening = self.opening_stock.get(node, 0.0)
                    rhs_terms.append(opening)
                else:
                    # Previous period inventory
                    rhs_terms.append(self.Inv[(node, t-1)])
                
                # Production (only if node is an IU)
                if self.node_types.get(node) == 'IU':
                    if (node, t) in self.P:
                        rhs_terms.append(self.P[(node, t)])
                
                # Inbound transport (sum of all incoming flows)
                inbound = []
                for (from_iu, to_iugu, trans_code, time_t) in self.X.keys():
                    if to_iugu == node and time_t == t:
                        inbound.append(self.X[(from_iu, to_iugu, trans_code, time_t)])  # Don't multiply again!
                
                if inbound:
                    rhs_terms.append(pulp.lpSum(inbound))
                
                # Outbound transport (sum of all outgoing flows)
                outbound = []
                for (from_iu, to_iugu, trans_code, time_t) in self.X.keys():
                    if from_iu == node and time_t == t:
                        outbound.append(self.X[(from_iu, to_iugu, trans_code, time_t)])
                
                if outbound:
                    rhs_terms.append(-pulp.lpSum(outbound))
                
                # Demand (subtract)
                if (node, t) in self.demand:
                    demand_val = self.demand[(node, t)]
                    rhs_terms.append(-demand_val)
                
                # Unmet demand (add back)
                if (node, t) in self.Unmet:
                    rhs_terms.append(self.Unmet[(node, t)])
                
                # Create constraint: Inv[n,t] = sum of all terms
                self.model += inv_var == pulp.lpSum(rhs_terms), f"InvBalance_{node}_{t}"
                constraint_count += 1
        
        print(f"  [OK] Added {constraint_count} inventory balance constraints")
        
        # 4. Minimum fulfillment constraints (if specified)
        constraint_count = 0
        for (iugu_code, t), min_fulfill_pct in self.min_fulfillment.items():
            if (iugu_code, t) in self.demand:
                demand_val = self.demand[(iugu_code, t)]
                min_fulfill = demand_val * (min_fulfill_pct / 100.0)
                
                # Calculate total supply to this node at time t
                supply_terms = []
                
                # Production if it's an IU
                if self.node_types.get(iugu_code) == 'IU':
                    if (iugu_code, t) in self.P:
                        supply_terms.append(self.P[(iugu_code, t)])
                
                # Inbound transport
                for (from_iu, to_iugu, trans_code, time_t) in self.X.keys():
                    if to_iugu == iugu_code and time_t == t:
                        multiplier = self.logistics[(from_iu, to_iugu, trans_code, time_t)][2]
                        supply_terms.append(multiplier * self.X[(from_iu, to_iugu, trans_code, time_t)])
                
                # Opening inventory (if first period)
                if t == sorted_periods[0]:
                    opening = self.opening_stock.get(iugu_code, 0.0)
                    if opening > 0:
                        supply_terms.append(opening)
                
                if supply_terms:
                    total_supply = pulp.lpSum(supply_terms)
                    unmet = self.Unmet.get((iugu_code, t), 0)
                    # Demand - Unmet >= MinFulfill
                    # Which means: Demand - Unmet >= MinFulfill
                    # Or: Unmet <= Demand - MinFulfill
                    if (iugu_code, t) in self.Unmet:
                        self.model += self.Unmet[(iugu_code, t)] <= demand_val - min_fulfill, \
                                     f"MinFulfill_{iugu_code}_{t}"
                        constraint_count += 1
        
        print(f"  [OK] Added {constraint_count} minimum fulfillment constraints")
        
        # 5. Closing stock constraints
        constraint_count = 0
        for (iugu_code, t), min_close in self.closing_stock_min.items():
            if (iugu_code, t) in self.Inv:
                self.model += self.Inv[(iugu_code, t)] >= min_close, f"MinCloseStock_{iugu_code}_{t}"
                constraint_count += 1
        
        for (iugu_code, t), max_close in self.closing_stock_max.items():
            if (iugu_code, t) in self.Inv:
                self.model += self.Inv[(iugu_code, t)] <= max_close, f"MaxCloseStock_{iugu_code}_{t}"
                constraint_count += 1
        
        print(f"  [OK] Added {constraint_count} closing stock constraints")
    
    def _set_objective(self):
        """
        Set the objective function: minimize total cost.
        
        Objective: minZ = Σ(i,t) PC_i,t · P_i,t + Σ(i,n,k,t) (FC_i,n,k,t + HC_n,t) · QM_i,n,k,t · X_i,n,k,t
        
        Where:
        - PC_i,t = Production cost for IU i at time t
        - P_i,t = Production variable for IU i at time t
        - FC_i,n,k,t = Freight cost for transport from IU i to node n using mode k at time t
        - HC_n,t = Holding cost at node n at time t
        - QM_i,n,k,t = Quantity multiplier for transport from IU i to node n using mode k at time t
        - X_i,n,k,t = Transport variable from IU i to node n using mode k at time t
        """
        
        objective_terms = []
        
        # Production cost terms: Σ(i,t) PC_i,t · P_i,t
        for (iu, t), var in self.P.items():
            if (iu, t) in self.production_cost:
                prod_cost = self.production_cost[(iu, t)]
                objective_terms.append(prod_cost * var)
        
        # Transport cost terms: Σ(i,n,k,t) (FC_i,n,k,t + HC_n,t) · QM_i,n,k,t · X_i,n,k,t
        for (from_iu, to_iugu, trans_code, t), var in self.X.items():
            freight_cost, handling_cost, multiplier = self.logistics[(from_iu, to_iugu, trans_code, t)]
            
            # FC_i,n,k,t = freight_cost (fixed cost)
            fixed_cost = freight_cost
            
            # HC_n,t = holding cost at destination node n at time t (default to 0 if not available)
            holding_cost = self.holding_cost.get((to_iugu, t), 0.0)
            
            # QM_i,n,k,t = multiplier
            quantity_multiplier = multiplier
            
            # Cost term: (FC + HC) * QM * X
            cost_per_unit = (fixed_cost + holding_cost) * quantity_multiplier
            objective_terms.append(cost_per_unit * var)
        
        # Large penalty for unmet demand
        PENALTY_UNMET = 10000  # Very large penalty to discourage unmet demand
        for (iugu_code, t), var in self.Unmet.items():
            objective_terms.append(PENALTY_UNMET * var)
        
        # Set objective
        self.model += pulp.lpSum(objective_terms), "Total_Cost"
        
        print(f"  [OK] Objective function set:")
        print(f"    - Production cost terms: {len([k for k in self.P.keys() if k in self.production_cost])}")
        print(f"    - Transport cost terms: {len(self.X)}")
        print(f"    - Unmet demand penalty terms: {len(self.Unmet)}")
    
    def diagnose_infeasibility(self):
        """Try to identify which constraints might be causing infeasibility."""
        if self.model is None:
            print("Model not built yet!")
            return
        
        print("\n" + "=" * 80)
        print("INFEASIBILITY DIAGNOSIS")
        print("=" * 80)
        
        # Check capacity vs demand
        total_capacity = sum(self.capacity.values())
        total_demand = sum(self.demand.values())
        print(f"\nCapacity vs Demand:")
        print(f"  Total Capacity: {total_capacity:,.0f}")
        print(f"  Total Demand: {total_demand:,.0f}")
        print(f"  Surplus/Deficit: {total_capacity - total_demand:,.0f}")
        
        if total_capacity < total_demand:
            print(f"  [WARN] Total capacity is less than total demand!")
        
        # Check closing stock requirements
        print(f"\nClosing Stock Requirements:")
        for (node, t), min_close in self.closing_stock_min.items():
            opening = self.opening_stock.get(node, 0)
            node_capacity = sum([cap for (iu, tp), cap in self.capacity.items() if iu == node and tp == t])
            print(f"  {node} (t={t}): Min close = {min_close:,.0f}, Opening = {opening:,.0f}, Capacity = {node_capacity:,.0f}")
            if min_close > opening + node_capacity:
                print(f"    [WARN] Min closing stock may be too high!")
        
        # Check transport constraints
        print(f"\nTransport Constraints:")
        restrictive_count = 0
        for constraint in self.transport_constraints:
            if constraint['bound_type'] == 'E' and constraint['value'] == 0:
                print(f"  [RESTRICTIVE] {constraint['iu_code']} -> {constraint['iugu_code']} = 0 (blocks route)")
                restrictive_count += 1
        
        if restrictive_count == 0:
            print(f"  [OK] No blocking transport constraints found")
        
        # Check minimum fulfillment
        if self.min_fulfillment:
            print(f"\nMinimum Fulfillment Requirements:")
            for (node, t), min_pct in self.min_fulfillment.items():
                if (node, t) in self.demand:
                    demand_val = self.demand[(node, t)]
                    min_fulfill = demand_val * (min_pct / 100.0)
                    print(f"  {node} (t={t}): Must fulfill at least {min_fulfill:,.0f} ({min_pct}% of {demand_val:,.0f})")
        
        print("\n" + "=" * 80)
    
    def solve(self, solver=None, verbose=True):
        """
        Solve the optimization model.
        
        Args:
            solver: PuLP solver to use (default: None, uses default solver)
            verbose: Whether to print solver output
        
        Returns:
            Status of the solution
        """
        if self.model is None:
            raise Exception("Model not built yet! Call build_model() first.")
        
        print("\n" + "=" * 80)
        print("SOLVING MODEL")
        print("=" * 80)
        
        if solver is None:
            # Try to use CBC solver (open source)
            try:
                solver = pulp.PULP_CBC_CMD(msg=1 if verbose else 0)
            except:
                solver = None
        
        self.model.solve(solver)
        
        status = pulp.LpStatus[self.model.status]
        print(f"\nSolution Status: {status}")
        
        if status == 'Optimal':
            print(f"Optimal Objective Value: {pulp.value(self.model.objective):,.2f}")
        elif status == 'Infeasible':
            print("[WARN] Model is infeasible - check constraints and data")
            self.diagnose_infeasibility()
        elif status == 'Unbounded':
            print("[WARN] Model is unbounded - check objective function")
        
        return status
    
    def get_solution_summary(self):
        """Get a summary of the solution."""
        if self.model is None or self.model.status != pulp.LpStatusOptimal:
            return None
        
        summary = {
            'production': {},
            'transport': {},
            'inventory': {},
            'unmet_demand': {},
            'total_cost': pulp.value(self.model.objective)
        }
        
        # Production
        for (iu, t), var in self.P.items():
            val = pulp.value(var)
            if val and val > 1e-6:  # Only non-zero values
                summary['production'][(iu, t)] = val
        
        # Transport
        for key, var in self.X.items():
            val = pulp.value(var)
            if val and val > 1e-6:
                summary['transport'][key] = val
        
        # Inventory
        for (node, t), var in self.Inv.items():
            val = pulp.value(var)
            if val and val > 1e-6:
                summary['inventory'][(node, t)] = val
        
        # Unmet demand
        for (iugu_code, t), var in self.Unmet.items():
            val = pulp.value(var)
            if val and val > 1e-6:
                summary['unmet_demand'][(iugu_code, t)] = val
        
        return summary
    
    def export_solution_to_excel(self, output_file):
        """Export solution to Excel file."""
        summary = self.get_solution_summary()
        if summary is None:
            print("No solution available to export")
            return
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # Production
            prod_data = []
            for (iu, t), val in summary['production'].items():
                prod_data.append({'IU CODE': iu, 'TIME PERIOD': t, 'PRODUCTION': val})
            if prod_data:
                pd.DataFrame(prod_data).to_excel(writer, sheet_name='Production', index=False)
            
            # Transport
            trans_data = []
            for (from_iu, to_iugu, trans_code, t), val in summary['transport'].items():
                trans_data.append({
                    'FROM IU CODE': from_iu,
                    'TO IUGU CODE': to_iugu,
                    'TRANSPORT CODE': trans_code,
                    'TIME PERIOD': t,
                    'QUANTITY': val
                })
            if trans_data:
                pd.DataFrame(trans_data).to_excel(writer, sheet_name='Transport', index=False)
            
            # Inventory
            inv_data = []
            for (node, t), val in summary['inventory'].items():
                inv_data.append({'IUGU CODE': node, 'TIME PERIOD': t, 'INVENTORY': val})
            if inv_data:
                pd.DataFrame(inv_data).to_excel(writer, sheet_name='Inventory', index=False)
            
            # Unmet demand
            unmet_data = []
            for (iugu_code, t), val in summary['unmet_demand'].items():
                unmet_data.append({'IUGU CODE': iugu_code, 'TIME PERIOD': t, 'UNMET DEMAND': val})
            if unmet_data:
                pd.DataFrame(unmet_data).to_excel(writer, sheet_name='UnmetDemand', index=False)
            
            # Summary
            summary_data = [{'METRIC': 'Total Cost', 'VALUE': summary['total_cost']}]
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
        
        print(f"\nSolution exported to: {output_file}")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    # Example usage - try to find available Excel file
    
    # Check for common file names in order of preference
    possible_files = [
        "clinker_data.xlsx",  # User's data file
        "test_clinker_data.xlsx",  # Test data file
    ]
    
    excel_file = None
    for file in possible_files:
        if os.path.exists(file):
            excel_file = file
            print(f"Using Excel file: {excel_file}")
            break
    
    if excel_file is None:
        print("=" * 80)
        print("ERROR: No Excel data file found!")
        print("=" * 80)
        print("\nPlease do one of the following:")
        print("1. Place your Excel file named 'clinker_data.xlsx' in this directory")
        print("2. Or run: python create_test_data.py  (to create test data)")
        print("3. Or update the file path in this script")
        print("\nCurrent directory:", os.getcwd())
        print("\nLooking for files:", possible_files)
        sys.exit(1)
    
    # Create and initialize model
    model = ClinkerOptimizationModel(excel_file)
    
    # Build the LP model
    model.build_model()
    
    # Solve the model
    status = model.solve(verbose=True)
    
    # Get solution summary
    if status == 'Optimal':
        summary = model.get_solution_summary()
        print("\n" + "=" * 80)
        print("SOLUTION SUMMARY")
        print("=" * 80)
        print(f"Total Cost: {summary['total_cost']:,.2f}")
        print(f"Production decisions: {len(summary['production'])}")
        print(f"Transport decisions: {len(summary['transport'])}")
        print(f"Inventory levels: {len(summary['inventory'])}")
        print(f"Unmet demand: {len(summary['unmet_demand'])}")
        
        # Export to Excel
        model.export_solution_to_excel("clinker_solution.xlsx")
    
    print("\n" + "=" * 80)
    print("OPTIMIZATION COMPLETE")
    print("=" * 80)

