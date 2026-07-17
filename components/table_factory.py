"""
Enterprise Design System: Reusable Table Component

Usage Example:
--------------
from frontend.components.table_factory import render_reusable_table
import pandas as pd

# Load operational datasets
df = pd.DataFrame([
    {"Station": "Kimara", "Line": "Blue Line", "Boardings": 48200},
    {"Station": "Morocco", "Line": "Gold Express", "Boardings": 18200}
])

# Render table with search and pagination (page size of 5)
render_reusable_table(df, page_size=5, key_suffix="stations_table")
"""

import streamlit as st
import pandas as pd

def render_reusable_table(df: pd.DataFrame, page_size: int = 5, key_suffix: str = ""):
    """
    Renders an interactive, responsive HTML table with pagination, filtering, 
    and a working export-to-CSV button.
    """
    if df is None or df.empty:
        st.markdown(
            '<div style="font-size: 0.875rem; color: var(--text-muted); text-align: center; padding: 20px;">'
            'No records available.</div>',
            unsafe_allow_html=True
        )
        return

    # 1. Search Box
    search_query = st.text_input(
        "Search Table Data", 
        value="", 
        placeholder="Search records...", 
        key=f"tbl_search_{key_suffix}", 
        label_visibility="collapsed"
    )
    
    # Filter rows based on search queries
    filtered_df = df.copy()
    if search_query:
        # Check if query matches in any cell of the row (case-insensitive)
        mask = filtered_df.astype(str).apply(
            lambda x: x.str.contains(search_query, case=False)
        ).any(axis=1)
        filtered_df = filtered_df[mask]
        
    # 2. Meta Actions Row: Total Count + Export Button
    col_meta, col_export = st.columns([8, 2])
    with col_meta:
        st.markdown(
            f'<div style="font-size: 0.85rem; color: var(--text-muted); padding-top: 8px;">'
            f'Showing {len(filtered_df)} of {len(df)} records</div>', 
            unsafe_allow_html=True
        )
    with col_export:
        st.markdown('<div class="ds-btn-secondary" style="float: right;">', unsafe_allow_html=True)
        # Convert filtered data to CSV for immediate download
        csv_data = filtered_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📤 Export CSV",
            data=csv_data,
            file_name=f"dart_export_{key_suffix}.csv",
            mime="text/csv",
            key=f"export_btn_{key_suffix}",
            use_container_width=True
        )
        st.markdown('</div>', unsafe_allow_html=True)
        
    # 3. Calculate Pagination
    total_rows = len(filtered_df)
    total_pages = max(1, (total_rows + page_size - 1) // page_size)
    
    page_state_key = f"tbl_page_idx_{key_suffix}"
    if page_state_key not in st.session_state:
        st.session_state[page_state_key] = 1
        
    # Keep current page index within bounds
    if st.session_state[page_state_key] > total_pages:
        st.session_state[page_state_key] = total_pages
    if st.session_state[page_state_key] < 1:
        st.session_state[page_state_key] = 1
        
    current_page = st.session_state[page_state_key]
    
    # Slice dataframe for pagination
    start_idx = (current_page - 1) * page_size
    end_idx = min(start_idx + page_size, total_rows)
    sliced_df = filtered_df.iloc[start_idx:end_idx]
    
    # 4. Render Table HTML
    if not sliced_df.empty:
        html_table = sliced_df.to_html(classes='styled-table', index=False, border=0)
        st.markdown(
            f'<div style="overflow-x: auto; border-radius: 8px; border: 1px solid var(--card-border);">'
            f'{html_table}</div>', 
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div style="font-size: 0.875rem; color: var(--text-muted); text-align: center; padding: 20px; '
            'border: 1px dashed var(--card-border); border-radius: 8px;">No matching records found.</div>',
            unsafe_allow_html=True
        )

    # 5. Render Pagination Controls
    col_prev, col_num, col_next = st.columns([1.5, 7, 1.5])
    
    with col_prev:
        st.markdown('<div class="ds-btn-ghost">', unsafe_allow_html=True)
        if st.button("◀ Prev", key=f"prev_btn_{key_suffix}", disabled=(current_page == 1)):
            st.session_state[page_state_key] = current_page - 1
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col_num:
        st.markdown(
            f'<div style="text-align: center; font-size: 0.85rem; color: var(--text-secondary); margin-top: 10px;">'
            f'Page {current_page} of {total_pages}</div>', 
            unsafe_allow_html=True
        )
        
    with col_next:
        st.markdown('<div class="ds-btn-ghost">', unsafe_allow_html=True)
        if st.button("Next ▶", key=f"next_btn_{key_suffix}", disabled=(current_page == total_pages)):
            st.session_state[page_state_key] = current_page + 1
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
