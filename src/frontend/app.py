import os

import requests
import streamlit as st


API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8001"
)


st.set_page_config(
    page_title="Boréal Marché",
    page_icon="🛒",
    layout="centered"
)

st.title("Boréal Marché Customer Intelligence")


tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Retention",
        "Recommendations",
        "Assistant",
        "Monitoring"
    ]
)


with tab1:
    st.subheader("Customer Retention Prediction")

    customer_id = st.text_input(
        "Customer ID",
        value="12346"
    )

    if st.button(
        "Predict retention",
        key="predict_button"
    ):
        response = requests.post(
            f"{API_URL}/predict",
            json={
                "customer_id": customer_id
            },
            timeout=60
        )

        if response.ok:
            result = response.json()

            st.metric(
                "Return probability",
                f"{result['return_probability']:.1%}"
            )

            st.metric(
                "At-risk probability",
                f"{result['at_risk_probability']:.1%}"
            )

            st.write(
                "Retention offer recommended:",
                result[
                    "recommend_retention_offer"
                ]
            )

        else:
            st.error(
                response.text
            )


with tab2:
    st.subheader("Product Recommendations")

    basket_text = st.text_input(
        "Basket product codes",
        value="22698"
    )

    top_k = st.number_input(
        "Number of recommendations",
        min_value=1,
        max_value=10,
        value=5
    )

    if st.button(
        "Get recommendations",
        key="recommend_button"
    ):
        basket_codes = [
            code.strip()
            for code in basket_text.split(",")
            if code.strip()
        ]

        response = requests.post(
            f"{API_URL}/recommend",
            json={
                "basket_codes": basket_codes,
                "top_k": int(top_k)
            },
            timeout=60
        )

        if response.ok:
            result = response.json()

            recommendations = result[
                "recommendations"
            ]

            if recommendations:
                for item in recommendations:
                    st.write(
                        f"**{item['product_code']}** "
                        f"- {item['product_name']}"
                    )

                    st.caption(
                        f"Confidence: "
                        f"{item['confidence']:.2f} | "
                        f"Lift: "
                        f"{item['lift']:.2f}"
                    )

            else:
                st.info(
                    "No recommendations found."
                )

        else:
            st.error(
                response.text
            )


with tab3:
    st.subheader("Customer Assistant")

    question = st.text_area(
        "Ask a question",
        value="What is the return policy?"
    )

    provider = st.selectbox(
        "Provider",
        [
            "rule",
            "openai",
            "ollama"
        ]
    )

    if st.button(
        "Ask",
        key="chat_button"
    ):
        response = requests.post(
            f"{API_URL}/chat",
            json={
                "question": question,
                "provider": provider
            },
            timeout=180
        )

        if response.ok:
            result = response.json()

            st.write(
                result["answer"]
            )

            citations = result.get(
                "citations",
                []
            )

            if citations:
                st.subheader(
                    "Citations"
                )

                for citation in citations:
                    st.write(
                        citation
                    )

        else:
            st.error(
                response.text
            )

with tab4:
    st.subheader("Monitoring Dashboard")

    response = requests.get(
        f"{API_URL}/monitoring",
        timeout=60
    )

    if response.ok:
        result = response.json()

        st.metric(
            "Total predictions",
            result["total_predictions"]
        )

        st.metric(
            "Average return probability",
            f"{result['average_return_probability']:.1%}"
        )

        st.metric(
            "Average at-risk probability",
            f"{result['average_at_risk_probability']:.1%}"
        )

        st.metric(
            "Retention offer rate",
            f"{result['retention_offer_rate']:.1%}"
        )

    else:
        st.error(
            response.text
        )