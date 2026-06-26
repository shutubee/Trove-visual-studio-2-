"""
Trove Visual Studio v2

A Streamlit tile showroom application for sample upload, tile gallery selection,
room idea generation, room visualisation, visible defect screening and quotations.
"""

import json
from datetime import datetime

import pandas as pd
import streamlit as st
from PIL import Image

from trove_core import (
    analyse_tile_defects,
    build_tile_board,
    calculate_quotation,
    create_room_plan_image,
    create_room_visual,
    create_selected_tile_palette,
    dataframe_to_csv_bytes,
    generate_room_idea,
    image_to_bytes,
)


st.set_page_config(
    page_title="Trove Visual Studio",
    page_icon="🏺",
    layout="wide",
)

if "samples" not in st.session_state:
    st.session_state.samples = []

if "quotation_items" not in st.session_state:
    st.session_state.quotation_items = []


st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.4rem;
        font-weight: 800;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.05rem;
        opacity: 0.78;
        margin-bottom: 1.2rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="main-title">Trove Visual Studio</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Tile sample upload, room ideas, selected tile concepts, defect check and quotation workspace.</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("Trove")

    page = st.radio(
        "Workspace",
        [
            "Dashboard",
            "Sample Library",
            "Tile Board",
            "Room Visualizer",
            "Room Idea Generator",
            "Defect Check",
            "Quotation",
            "Export Pack",
        ],
    )

    st.divider()

    project_name = st.text_input("Project name", "Trove Customer Concept")
    client_name = st.text_input("Client name", "Walk-in Customer")
    gst_rate = st.number_input("GST %", min_value=0.0, max_value=28.0, value=18.0, step=1.0)


# -----------------------------
# Dashboard
# -----------------------------
if page == "Dashboard":
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Tile Samples", len(st.session_state.samples))

    with c2:
        st.metric("Quotation Items", len(st.session_state.quotation_items))

    with c3:
        if st.session_state.quotation_items:
            df_quote = pd.DataFrame(st.session_state.quotation_items)
            result = calculate_quotation(df_quote, gst_rate)
            st.metric("Grand Total", f"₹{result['grand_total']:,.0f}")
        else:
            st.metric("Grand Total", "₹0")

    with c4:
        st.metric("Room Ideas", "Ready")

    st.divider()

    st.subheader("Showroom Workflow")
    st.write(
        """
        Trove Visual Studio helps a tile showroom convert available tile samples into
        customer-facing design ideas. Upload tile samples, select floor/wall/accent tiles,
        enter room dimensions and fixture counts, then generate tile placement ideas,
        lighting suggestions, simple plan visuals and quantity estimates.
        """
    )

    st.info(
        "Start with Sample Library. Then use Room Idea Generator for customer-specific design options."
    )


# -----------------------------
# Sample Library
# -----------------------------
elif page == "Sample Library":
    st.subheader("Upload Tile Samples")

    uploaded = st.file_uploader(
        "Upload available tile photos",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
    )

    if uploaded:
        for file in uploaded:
            image = Image.open(file).convert("RGB")

            exists = any(sample["name"] == file.name for sample in st.session_state.samples)

            if not exists:
                metrics = analyse_tile_defects(image)
                st.session_state.samples.append(
                    {
                        "name": file.name,
                        "image": image,
                        "metrics": metrics,
                    }
                )

        st.success(f"{len(uploaded)} file(s) processed.")

    st.divider()

    if not st.session_state.samples:
        st.warning("No tile samples uploaded yet.")
    else:
        st.subheader("Available Tile Gallery")

        cols = st.columns(3)

        for idx, sample in enumerate(st.session_state.samples):
            with cols[idx % 3]:
                st.image(sample["image"], caption=sample["name"], use_container_width=True)

                metrics = sample["metrics"]
                st.caption(
                    f"Quality score: {metrics['quality_score']}/100 | Risk: {metrics['risk_level']}"
                )

                if st.button("Remove", key=f"remove_{idx}"):
                    st.session_state.samples.pop(idx)
                    st.rerun()


# -----------------------------
# Tile Board
# -----------------------------
elif page == "Tile Board":
    st.subheader("Tile Board Generator")

    if not st.session_state.samples:
        st.warning("Upload tile samples first.")
    else:
        names = [sample["name"] for sample in st.session_state.samples]
        selected_names = st.multiselect("Choose samples for board", names, default=names[:4])

        c1, c2, c3 = st.columns(3)

        with c1:
            rows = st.slider("Rows", 1, 8, 3)

        with c2:
            cols = st.slider("Columns", 1, 8, 4)

        with c3:
            tile_px = st.slider("Tile size px", 120, 420, 220)

        selected_images = [
            sample["image"]
            for sample in st.session_state.samples
            if sample["name"] in selected_names
        ]

        if selected_images:
            board = build_tile_board(selected_images, rows=rows, cols=cols, tile_px=tile_px)
            st.image(board, caption="Generated Tile Board", use_container_width=True)

            st.download_button(
                "Download tile board PNG",
                data=image_to_bytes(board),
                file_name="trove_tile_board.png",
                mime="image/png",
            )
        else:
            st.warning("Select at least one sample.")


# -----------------------------
# Room Visualizer
# -----------------------------
elif page == "Room Visualizer":
    st.subheader("Room Photo Visualizer")

    room_file = st.file_uploader(
        "Upload room photo",
        type=["png", "jpg", "jpeg", "webp"],
        key="room_upload",
    )

    if not st.session_state.samples:
        st.warning("Upload tile samples first.")
    elif room_file is None:
        st.info("Upload a room photo to generate a quick visual concept.")
    else:
        room_image = Image.open(room_file).convert("RGB")

        names = [sample["name"] for sample in st.session_state.samples]
        selected_name = st.selectbox("Choose tile sample", names)

        opacity = st.slider("Tile overlay opacity", 0.1, 0.9, 0.45, 0.05)
        area = st.selectbox(
            "Apply tile to area",
            ["Floor / lower half", "Back wall / middle band", "Full image concept"],
        )

        tile_image = next(
            sample["image"]
            for sample in st.session_state.samples
            if sample["name"] == selected_name
        )

        visual = create_room_visual(
            room_image=room_image,
            tile_image=tile_image,
            opacity=opacity,
            area=area,
        )

        c1, c2 = st.columns(2)

        with c1:
            st.image(room_image, caption="Original Room", use_container_width=True)

        with c2:
            st.image(visual, caption="Trove Visualized Look", use_container_width=True)

        st.download_button(
            "Download visualized room PNG",
            data=image_to_bytes(visual),
            file_name="trove_room_visualizer.png",
            mime="image/png",
        )


# -----------------------------
# Room Idea Generator
# -----------------------------
elif page == "Room Idea Generator":
    st.subheader("Room Idea Generator")

    st.write(
        """
        Select tiles from the uploaded gallery, enter room dimensions and room needs,
        then generate a showroom-ready idea with tile placement, fixture logic,
        lighting suggestion, quantity estimate and a simple plan visual.
        """
    )

    if not st.session_state.samples:
        st.warning("Upload tile samples first in the Sample Library.")
    else:
        sample_names = [sample["name"] for sample in st.session_state.samples]

        st.markdown("### 1. Room Details")

        c1, c2, c3 = st.columns(3)

        with c1:
            room_type = st.selectbox(
                "Room type",
                [
                    "Bathroom",
                    "Kitchen",
                    "Living Room",
                    "Bedroom",
                    "Balcony",
                    "Commercial Washroom",
                    "Restaurant / Cafe",
                    "Office Reception",
                ],
            )

        with c2:
            design_mood = st.selectbox(
                "Design mood",
                [
                    "Warm Minimal",
                    "Luxury Marble",
                    "Indian Contemporary",
                    "Moorish / Patterned",
                    "Hotel Style",
                    "Earthy Natural",
                    "High Gloss Modern",
                    "Matte Calm",
                    "Bold Feature Wall",
                ],
            )

        with c3:
            budget_level = st.selectbox(
                "Budget level",
                ["Value", "Mid Range", "Premium", "Luxury"],
            )

        st.markdown("### 2. Room Dimensions")

        d1, d2, d3 = st.columns(3)

        with d1:
            length_ft = st.number_input("Length ft", min_value=1.0, value=8.0, step=0.5)

        with d2:
            width_ft = st.number_input("Width ft", min_value=1.0, value=6.0, step=0.5)

        with d3:
            height_ft = st.number_input("Wall height ft", min_value=1.0, value=9.0, step=0.5)

        st.markdown("### 3. Fixtures and Services")

        f1, f2, f3, f4 = st.columns(4)

        with f1:
            showers = st.number_input("Showers", min_value=0, value=1, step=1)

        with f2:
            basins = st.number_input("Basins", min_value=0, value=1, step=1)

        with f3:
            wcs = st.number_input("WCs", min_value=0, value=1, step=1)

        with f4:
            mirrors = st.number_input("Mirrors", min_value=0, value=1, step=1)

        l1, l2, l3 = st.columns(3)

        with l1:
            ceiling_lights = st.number_input("Ceiling lights", min_value=0, value=2, step=1)

        with l2:
            mirror_lights = st.number_input("Mirror / vanity lights", min_value=0, value=1, step=1)

        with l3:
            accent_lights = st.number_input("Accent lights", min_value=0, value=1, step=1)

        st.markdown("### 4. Select Tiles from Gallery")

        t1, t2, t3 = st.columns(3)

        with t1:
            floor_tile_name = st.selectbox("Floor tile", sample_names, key="floor_tile_select")

        with t2:
            wall_tile_name = st.selectbox("Main wall tile", sample_names, key="wall_tile_select")

        with t3:
            accent_tile_name = st.selectbox("Accent / feature tile", sample_names, key="accent_tile_select")

        floor_tile = next(sample for sample in st.session_state.samples if sample["name"] == floor_tile_name)
        wall_tile = next(sample for sample in st.session_state.samples if sample["name"] == wall_tile_name)
        accent_tile = next(sample for sample in st.session_state.samples if sample["name"] == accent_tile_name)

        st.markdown("### Selected Tile Palette")

        palette = create_selected_tile_palette(
            floor_tile["image"],
            wall_tile["image"],
            accent_tile["image"],
            labels=["Floor Tile", "Main Wall Tile", "Accent Tile"],
        )

        st.image(palette, caption="Selected Tile Palette", use_container_width=True)

        st.download_button(
            "Download selected tile palette PNG",
            data=image_to_bytes(palette),
            file_name="trove_selected_tile_palette.png",
            mime="image/png",
        )

        st.divider()

        if st.button("Generate Room Idea", type="primary"):
            room_data = {
                "room_type": room_type,
                "design_mood": design_mood,
                "budget_level": budget_level,
                "length_ft": length_ft,
                "width_ft": width_ft,
                "height_ft": height_ft,
                "showers": showers,
                "basins": basins,
                "wcs": wcs,
                "mirrors": mirrors,
                "ceiling_lights": ceiling_lights,
                "mirror_lights": mirror_lights,
                "accent_lights": accent_lights,
                "floor_tile_name": floor_tile_name,
                "wall_tile_name": wall_tile_name,
                "accent_tile_name": accent_tile_name,
            }

            idea = generate_room_idea(room_data)

            plan_image = create_room_plan_image(
                room_data=room_data,
                floor_tile=floor_tile["image"],
                wall_tile=wall_tile["image"],
                accent_tile=accent_tile["image"],
            )

            st.markdown("## Generated Design Idea")

            c1, c2 = st.columns([1.1, 0.9])

            with c1:
                st.markdown("### Customer Concept")
                st.write(idea["customer_concept"])

                st.markdown("### Tile Placement")
                st.write(idea["tile_placement"])

                st.markdown("### Lighting Idea")
                st.write(idea["lighting_idea"])

                st.markdown("### Fixture Layout")
                st.write(idea["fixture_layout"])

            with c2:
                st.image(plan_image, caption="Simple Room Layout Idea", use_container_width=True)

                st.download_button(
                    "Download room plan PNG",
                    data=image_to_bytes(plan_image),
                    file_name="trove_room_plan_idea.png",
                    mime="image/png",
                )

            st.markdown("### Area and Quantity Estimate")

            estimate_df = pd.DataFrame(idea["estimate_table"])
            st.dataframe(estimate_df, use_container_width=True)

            st.download_button(
                "Download idea estimate CSV",
                data=dataframe_to_csv_bytes(estimate_df),
                file_name="trove_room_idea_estimate.csv",
                mime="text/csv",
            )

            st.markdown("### Design Notes")
            for note in idea["design_notes"]:
                st.write(f"- {note}")

            export_idea = {
                "project_name": project_name,
                "client_name": client_name,
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "room_data": room_data,
                "idea": idea,
            }

            st.download_button(
                "Download room idea JSON",
                data=json.dumps(export_idea, indent=2).encode("utf-8"),
                file_name="trove_room_idea.json",
                mime="application/json",
            )


# -----------------------------
# Defect Check
# -----------------------------
elif page == "Defect Check":
    st.subheader("Visible Defect Check")

    st.write(
        """
        This is a showroom-side visual screening tool. It does not replace ceramic laboratory testing,
        but it helps flag possible visible issues such as blur, uneven lighting, stains,
        strong edge noise or surface inconsistency.
        """
    )

    if not st.session_state.samples:
        st.warning("Upload tile samples first.")
    else:
        rows = []

        for sample in st.session_state.samples:
            metrics = sample["metrics"]
            rows.append(
                {
                    "Sample": sample["name"],
                    "Quality Score": metrics["quality_score"],
                    "Risk Level": metrics["risk_level"],
                    "Sharpness": metrics["sharpness"],
                    "Brightness": metrics["brightness"],
                    "Contrast": metrics["contrast"],
                    "Edge Intensity": metrics["edge_intensity"],
                    "Possible Issues": ", ".join(metrics["possible_issues"]),
                }
            )

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)

        selected = st.selectbox(
            "Inspect sample",
            [sample["name"] for sample in st.session_state.samples],
        )

        sample = next(s for s in st.session_state.samples if s["name"] == selected)

        c1, c2 = st.columns([0.8, 1.2])

        with c1:
            st.image(sample["image"], caption=sample["name"], use_container_width=True)

        with c2:
            st.json(sample["metrics"])

        st.download_button(
            "Download defect report CSV",
            data=dataframe_to_csv_bytes(df),
            file_name="trove_defect_report.csv",
            mime="text/csv",
        )


# -----------------------------
# Quotation
# -----------------------------
elif page == "Quotation":
    st.subheader("Customer Quotation")

    with st.expander("Upload quotation CSV"):
        st.caption("Expected columns: item, area_sqft, rate_per_sqft, quantity_boxes")

        quotation_csv = st.file_uploader(
            "Upload CSV",
            type=["csv"],
            key="quotation_csv",
        )

        if quotation_csv:
            df_uploaded = pd.read_csv(quotation_csv)
            required = {"item", "area_sqft", "rate_per_sqft", "quantity_boxes"}

            if required.issubset(df_uploaded.columns):
                st.session_state.quotation_items = df_uploaded.to_dict("records")
                st.success("Quotation CSV loaded.")
            else:
                st.error("CSV must contain: item, area_sqft, rate_per_sqft, quantity_boxes")

    st.divider()

    with st.form("manual_quote_form"):
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            item = st.text_input("Item / Tile name")

        with c2:
            area_sqft = st.number_input("Area sq.ft", min_value=0.0, value=100.0, step=5.0)

        with c3:
            rate_per_sqft = st.number_input("Rate / sq.ft ₹", min_value=0.0, value=120.0, step=5.0)

        with c4:
            quantity_boxes = st.number_input("Boxes", min_value=0.0, value=5.0, step=1.0)

        submitted = st.form_submit_button("Add item")

        if submitted:
            if item.strip():
                st.session_state.quotation_items.append(
                    {
                        "item": item.strip(),
                        "area_sqft": area_sqft,
                        "rate_per_sqft": rate_per_sqft,
                        "quantity_boxes": quantity_boxes,
                    }
                )
                st.success("Item added.")
            else:
                st.error("Enter item name.")

    st.divider()

    if not st.session_state.quotation_items:
        st.warning("No quotation items yet.")
    else:
        df_quote = pd.DataFrame(st.session_state.quotation_items)
        result = calculate_quotation(df_quote, gst_rate)
        df_result = result["items"]

        st.dataframe(df_result, use_container_width=True)

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric("Subtotal", f"₹{result['subtotal']:,.2f}")

        with c2:
            st.metric("GST", f"₹{result['gst_amount']:,.2f}")

        with c3:
            st.metric("Grand Total", f"₹{result['grand_total']:,.2f}")

        st.download_button(
            "Download quotation CSV",
            data=dataframe_to_csv_bytes(df_result),
            file_name="trove_quotation.csv",
            mime="text/csv",
        )

        if st.button("Clear quotation"):
            st.session_state.quotation_items = []
            st.rerun()


# -----------------------------
# Export Pack
# -----------------------------
elif page == "Export Pack":
    st.subheader("Export Customer Pack")

    export_data = {
        "project_name": project_name,
        "client_name": client_name,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "sample_count": len(st.session_state.samples),
        "samples": [
            {
                "name": sample["name"],
                "defect_metrics": sample["metrics"],
            }
            for sample in st.session_state.samples
        ],
        "quotation_items": st.session_state.quotation_items,
        "gst_rate": gst_rate,
    }

    if st.session_state.quotation_items:
        quote_df = pd.DataFrame(st.session_state.quotation_items)
        quote_result = calculate_quotation(quote_df, gst_rate)
        export_data["quotation_summary"] = {
            "subtotal": quote_result["subtotal"],
            "gst_amount": quote_result["gst_amount"],
            "grand_total": quote_result["grand_total"],
        }

    st.json(export_data)

    st.download_button(
        "Download customer pack JSON",
        data=json.dumps(export_data, indent=2).encode("utf-8"),
        file_name="trove_customer_pack.json",
        mime="application/json",
    )
