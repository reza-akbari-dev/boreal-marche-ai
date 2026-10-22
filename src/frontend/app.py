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

language = st.selectbox(
    "Language / Langue",
    ["English", "Français"]
)

TEXT = {
    "English": {
        "retention": "Retention",
        "recommendations": "Recommendations",
        "assistant": "Assistant",
        "monitoring": "Monitoring",
        "about": "About"
    },
    "Français": {
        "retention": "Rétention",
        "recommendations": "Recommandations",
        "assistant": "Assistant",
        "monitoring": "Surveillance",
        "about": "À propos"
    }
}

t = TEXT[language]

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        t["retention"],
        t["recommendations"],
        t["assistant"],
        t["monitoring"],
        t["about"]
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

    try:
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

            status = result["status"]

            if status == "green":
                st.success("System status: GREEN")
            elif status == "yellow":
                st.warning("System status: YELLOW")
            else:
                st.error("System status: RED")

        else:
            st.error(
                "Monitoring service returned an error."
            )

    except requests.RequestException:
        st.warning(
            "Monitoring API is currently unavailable."
        )

with tab5:
    st.subheader("About Boréal Marché")

    st.markdown(
        """
        ### Model

        The retention model is a Gradient Boosting Classifier.

        It estimates the probability that a customer will return and helps identify customers who may need a retention offer.

        Final model performance:

        - PR-AUC: 0.7594
        - ROC-AUC: 0.7800
        - Brier score: 0.2010
        - Business threshold: 0.51

        ### Data provenance

        The project uses the public UCI Online Retail II dataset.

        The dataset was re-skinned as **Boréal Marché** for this educational project.

        The original dataset contains historical retail transactions and is not proprietary Boréal Marché customer data.

        ### Privacy

        Customer information should only be used for the purposes required by the system.

        The project follows data-minimization principles and avoids exposing unnecessary personal information.

        Model predictions are intended to support human decisions and should not be treated as automatic final decisions.

        ### Human review

        A retention recommendation does not automatically trigger an action.

        A human user reviews the recommendation before a customer retention action is taken.

        ### Architecture

        Main system components:

        **Streamlit Frontend**
        → **FastAPI API**
        → **Retention Model / Recommendation Engine / Assistant**
        → **PostgreSQL Database**

        The assistant can use Rule, OpenAI, or Ollama providers.

        ### Project documentation

        Additional documentation is available in:

        - `docs/model_card.md`
        - `docs/data_card.md`
        - `docs/governance.md`
        """
    )