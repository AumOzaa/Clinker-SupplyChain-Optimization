"""
Clinker Optimization Model - Web Interface
A clean, professional frontend for the supply chain optimization model.
"""

import streamlit as st
import pandas as pd
import os
import tempfile
import time
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from clinker_optimization import ClinkerOptimizationModel

# Page configuration
st.set_page_config(
    page_title="Clinker Optimization",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #1f77b4;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3cd;
        border: 1px solid #ffc107;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        font-weight: 600;
        border-radius: 6px;
        padding: 0.5rem 1rem;
    }
    .stButton>button:hover {
        background-color: #1565c0;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'model' not in st.session_state:
    st.session_state.model = None
if 'solution_summary' not in st.session_state:
    st.session_state.solution_summary = None
if 'excel_file_path' not in st.session_state:
    st.session_state.excel_file_path = None
if 'solution_file_data' not in st.session_state:
    st.session_state.solution_file_data = None
if 'solution_file_name' not in st.session_state:
    st.session_state.solution_file_name = None

def main():
    # Header
    st.markdown('<h1 class="main-header">📊 Clinker Supply Chain Optimization</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Multi-Period Supply Chain Network Flow & Inventory Optimization Model</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        st.markdown("---")
        
        # File upload
        st.subheader("📁 Upload Data")
        uploaded_file = st.file_uploader(
            "Upload Excel File",
            type=['xlsx', 'xls'],
            help="Upload your Excel file containing all required sheets"
        )
        
        if uploaded_file is not None:
            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
                tmp_file.write(uploaded_file.getvalue())
                st.session_state.excel_file_path = tmp_file.name
                st.success(f"✅ File uploaded: {uploaded_file.name}")
        
        st.markdown("---")
        
        # Quick info
        st.subheader("ℹ️ About")
        st.info("""
        This tool optimizes clinker production, 
        transportation, and inventory across 
        Industrial Units (IU) and Distribution 
        Hubs (GU) over multiple time periods.
        """)
        
        st.markdown("---")
        st.caption("Built with Streamlit & PuLP")
    
    # Main content area
    if st.session_state.excel_file_path is None:
        show_upload_screen()
    else:
        show_optimization_interface()
    
    # Footer
    st.markdown("---")
    st.caption("© 2024 Clinker Optimization Model | Operations Research Solution")

def show_upload_screen():
    """Show initial upload screen with instructions."""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.info("""
        👆 **Please upload your Excel file using the sidebar**
        
        Your Excel file should contain the following sheets:
        - ClinkerCapacity
        - ProductionCost
        - ClinkerDemand
        - IUGUOpeningStock
        - IUGUClosingStock
        - LogisticsIUGU
        - IUGUConstraint
        - IUGUType
        """)
        
        # Example data option
        st.markdown("### 🧪 Try with Test Data")
        if st.button("Generate Test Data"):
            from create_test_data import create_test_data
            test_file = create_test_data("test_data.xlsx")
            st.success(f"Test data created: {test_file}")
            st.info("You can now upload this file to test the model")

def show_optimization_interface():
    """Show the main optimization interface."""
    
    # Tabs for different sections
    tab1, tab2, tab3, tab4 = st.tabs(["🏠 Overview", "⚡ Run Optimization", "📈 Results", "📥 Download"])
    
    with tab1:
        show_overview_tab()
    
    with tab2:
        show_optimization_tab()
    
    with tab3:
        show_results_tab()
    
    with tab4:
        show_download_tab()

def show_overview_tab():
    """Show overview of uploaded data."""
    st.header("📋 Data Overview")
    
    try:
        # Load and display data summary
        model = ClinkerOptimizationModel(st.session_state.excel_file_path)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Time Periods", len(model.time_periods))
        with col2:
            st.metric("IU Nodes", len(model.iu_codes))
        with col3:
            st.metric("GU Nodes", len(model.gu_codes))
        with col4:
            st.metric("Total Nodes", len(model.all_nodes))
        
        st.markdown("---")
        
        # Data tables
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Capacity Summary")
            capacity_df = pd.DataFrame([
                {"IU": iu, "Period": t, "Capacity": cap}
                for (iu, t), cap in model.capacity.items()
            ])
            if not capacity_df.empty:
                st.dataframe(capacity_df, hide_index=True)
        
        with col2:
            st.subheader("📦 Demand Summary")
            demand_df = pd.DataFrame([
                {"Node": node, "Period": t, "Demand": dem}
                for (node, t), dem in model.demand.items()
            ])
            if not demand_df.empty:
                st.dataframe(demand_df, hide_index=True)
        
        # Store model in session state
        st.session_state.model = model
        
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        st.info("Please check that your Excel file contains all required sheets with correct column names.")
        
        # Show detailed error for debugging
        import traceback
        with st.expander("🔍 Show detailed error information"):
            st.code(traceback.format_exc())
        
        # Clear any previously stored model since this one failed
        if 'model' in st.session_state:
            st.session_state.model = None

def show_optimization_tab():
    """Show optimization run interface."""
    st.header("⚡ Run Optimization")
    
    if st.session_state.model is None:
        st.warning("Please wait for data to load in the Overview tab first.")
        return
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.info("""
        **Ready to optimize!** Click the button below to build and solve the optimization model.
        This may take a few moments depending on the size of your data.
        """)
    
    with col2:
        if st.button("🚀 Run Optimization", type="primary"):
            run_optimization()

def run_optimization():
    """Run the optimization model."""
    if st.session_state.model is None:
        st.error("Model not initialized. Please check your data in the Overview tab.")
        return
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Build model
        status_text.text("Building optimization model...")
        progress_bar.progress(20)
        st.session_state.model.build_model()
        
        status_text.text("Solving optimization model...")
        progress_bar.progress(60)
        
        # Solve
        status = st.session_state.model.solve(verbose=False)
        progress_bar.progress(100)
        
        if status == 'Optimal':
            st.session_state.solution_summary = st.session_state.model.get_solution_summary()
            st.success("✅ Optimization completed successfully!")
            st.balloons()
        else:
            st.warning(f"⚠️ Model status: {status}")
            if status == 'Infeasible':
                st.info("The model is infeasible. Check the diagnostic information below.")
                # Show diagnostics
                with st.expander("🔍 Infeasibility Diagnostics"):
                    st.session_state.model.diagnose_infeasibility()
        
        status_text.empty()
        progress_bar.empty()
        
    except Exception as e:
        st.error(f"Error during optimization: {str(e)}")
        import traceback
        with st.expander("Error Details"):
            st.code(traceback.format_exc())

def show_results_tab():
    """Show optimization results."""
    st.header("📈 Optimization Results")
    
    if st.session_state.solution_summary is None:
        st.info("👈 Please run the optimization first in the 'Run Optimization' tab.")
        return
    
    summary = st.session_state.solution_summary
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Cost",
            f"₹{summary['total_cost']:,.0f}",
            help="Total optimization cost"
        )
    
    with col2:
        st.metric(
            "Production Decisions",
            len(summary['production']),
            help="Number of production decisions"
        )
    
    with col3:
        st.metric(
            "Transport Decisions",
            len(summary['transport']),
            help="Number of transport decisions"
        )
    
    with col4:
        unmet_count = len(summary['unmet_demand'])
        st.metric(
            "Unmet Demand",
            unmet_count,
            delta="✅ All satisfied" if unmet_count == 0 else f"⚠️ {unmet_count} locations",
            help="Number of locations with unmet demand"
        )
    
    st.markdown("---")
    
    # Detailed results
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🏭 Production Decisions")
        if summary['production']:
            prod_df = pd.DataFrame([
                {"IU": iu, "Period": t, "Production": f"{val:,.0f}"}
                for (iu, t), val in summary['production'].items()
            ])
            st.dataframe(prod_df, hide_index=True)
            
            # Production chart
            if len(prod_df) > 0:
                fig = px.bar(
                    prod_df,
                    x='IU',
                    y='Production',
                    title="Production by IU",
                    color='IU',
                    text='Production'
                )
                fig.update_layout(showlegend=False, height=300)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No production decisions in solution.")
    
    with col2:
        st.subheader("🚚 Transport Decisions")
        if summary['transport']:
            trans_df = pd.DataFrame([
                {
                    "From": from_iu,
                    "To": to_iugu,
                    "Mode": trans_code,
                    "Period": t,
                    "Quantity": f"{val:,.0f}"
                }
                for (from_iu, to_iugu, trans_code, t), val in summary['transport'].items()
            ])
            st.dataframe(trans_df, hide_index=True)
        else:
            st.info("No transport decisions in solution.")
    
    # Inventory levels
    st.subheader("📦 Inventory Levels")
    if summary['inventory']:
        inv_df = pd.DataFrame([
            {"Node": node, "Period": t, "Inventory": f"{val:,.0f}"}
            for (node, t), val in summary['inventory'].items()
        ])
        
        col1, col2 = st.columns([2, 1])
        with col1:
            st.dataframe(inv_df, hide_index=True)
        
        with col2:
            # Inventory summary chart
            if len(inv_df) > 0:
                inv_summary = inv_df.groupby('Node')['Inventory'].sum().reset_index()
                fig = px.pie(
                    inv_summary,
                    values='Inventory',
                    names='Node',
                    title="Inventory Distribution"
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
    
    # Unmet demand
    if summary['unmet_demand']:
        st.subheader("⚠️ Unmet Demand")
        unmet_df = pd.DataFrame([
            {"Node": node, "Period": t, "Unmet": f"{val:,.0f}"}
            for (node, t), val in summary['unmet_demand'].items()
        ])
        st.dataframe(unmet_df, hide_index=True)

def show_download_tab():
    """Show download interface for results."""
    st.header("📥 Download Results")
    
    if st.session_state.solution_summary is None:
        st.info("👈 Please run the optimization first to generate results.")
        return
    
    if st.session_state.model is None:
        st.error("Model not available.")
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Export Solution")
        st.info("Download the complete solution as an Excel file.")
        
        # Generate solution file using temporary file
        if st.button("💾 Generate Solution Excel"):
            try:
                # Use temporary file to avoid permission issues
                with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
                    temp_output = tmp_file.name
                
                # Export solution to temp file
                st.session_state.model.export_solution_to_excel(temp_output)
                
                # Read file into memory immediately after creation
                if os.path.exists(temp_output):
                    try:
                        with open(temp_output, 'rb') as f:
                            file_data = f.read()
                        
                        # Store in session state for download
                        st.session_state.solution_file_data = file_data
                        st.session_state.solution_file_name = "clinker_solution.xlsx"
                        st.success("✅ Solution file generated successfully!")
                        
                        # Clean up temp file
                        try:
                            os.remove(temp_output)
                        except:
                            pass
                    except PermissionError as pe:
                        st.error("⚠️ File access error. Please try again.")
                        # Try to delete the temp file
                        try:
                            if os.path.exists(temp_output):
                                os.remove(temp_output)
                        except:
                            pass
                else:
                    st.error("❌ Solution file was not created.")
            except Exception as e:
                st.error(f"❌ Error generating solution: {str(e)}")
        
        # Show download button if file is ready
        if 'solution_file_data' in st.session_state and st.session_state.solution_file_data:
            st.download_button(
                label="⬇️ Download Solution File",
                data=st.session_state.solution_file_data,
                file_name=st.session_state.solution_file_name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    
    with col2:
        st.subheader("📋 Export Summary")
        st.info("Download a summary report as CSV.")
        
        summary = st.session_state.solution_summary
        
        # Create summary CSV
        summary_data = {
            "Metric": ["Total Cost", "Production Decisions", "Transport Decisions", 
                       "Inventory Levels", "Unmet Demand Locations"],
            "Value": [
                f"₹{summary['total_cost']:,.2f}",
                len(summary['production']),
                len(summary['transport']),
                len(summary['inventory']),
                len(summary['unmet_demand'])
            ]
        }
        summary_df = pd.DataFrame(summary_data)
        
        csv = summary_df.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Summary CSV",
            data=csv,
            file_name="optimization_summary.csv",
            mime="text/csv"
        )

if __name__ == "__main__":
    main()

