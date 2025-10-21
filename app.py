import streamlit as st
import requests
import pandas as pd
import json

# --- Configuration & Secrets ---
# 🚨 IMPORTANT: Replace "YOUR_RAPIDAPI_KEY" with your actual key from RapidAPI.
# For production use, Streamlit recommends storing this key in st.secrets.
# (See the sidebar setup note in the app for more details)
RAPIDAPI_KEY = "7ef75016e6mshd080ad5607cce21p1878a4jsn7352066fcd77" 
RAPIDAPI_HOST = "zillow56.p.rapidapi.com"

# --- Function to Call API and Cache Results ---
@st.cache_data(show_spinner="Searching Zillow listings...")
def search_properties(location_query):
    """
    Fetches property data from the Zillow RapidAPI endpoint.

    NOTE: The exact key names for property details (price, beds, etc.) 
    are assumed based on common real estate API structures. 
    You may need to adjust the data extraction logic inside the loop 
    (e.g., p.get('price')) if the API response uses different names.
    """
    if not location_query:
        return pd.DataFrame()

    url = f"https://{RAPIDAPI_HOST}/search"
    querystring = {"location": location_query}

    headers = {
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": RAPIDAPI_HOST
    }

    try:
        response = requests.get(url, headers=headers, params=querystring, timeout=10)
        response.raise_for_status() # Raises an HTTPError for bad status codes

        data = response.json()
        
        # Attempt to find the list of properties in the response
        property_list = []
        if 'properties' in data and isinstance(data['properties'], list):
            property_list = data['properties']
        elif 'results' in data and isinstance(data['results'], list):
             property_list = data['results']
        else:
            st.error("API response did not contain expected property list ('properties' or 'results' key missing).")
            # st.json(data) # Uncomment for debugging the raw response
            return pd.DataFrame()

        # Extract relevant fields into records
        records = []
        for p in property_list:
            # Safely get nested address information
            address_info = p.get('address', {})
            
            # Data Mapping (adjust keys as necessary for the exact API structure)
            records.append({
                'ZPID': p.get('zpid', 'N/A'),
                'Status': p.get('statusText', 'N/A'),
                'Price ($)': p.get('price', p.get('listPrice', 'N/A')),
                'Bedrooms': p.get('beds', p.get('bedrooms', 'N/A')),
                'Bathrooms': p.get('baths', p.get('bathrooms', 'N/A')),
                'SqFt': p.get('livingArea', 'N/A'),
                'Full Address': f"{address_info.get('streetAddress', '')}, {address_info.get('city', '')}, {address_info.get('state', '')} {address_info.get('zipcode', '')}",
                'Details Link': p.get('detailUrl', '#') # Link to Zillow property page
            })

        df = pd.DataFrame(records)
        return df

    except requests.exceptions.HTTPError as e:
        st.error(f"HTTP Error: Could not connect to API. Status code: {e.response.status_code}. Please check your API key and subscription.")
        return pd.DataFrame()
    except requests.exceptions.RequestException as e:
        st.error(f"Network Error: Could not connect to API: {e}")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"An unexpected error occurred during data processing: {e}")
        return pd.DataFrame()

# --- Streamlit UI Layout ---
def main():
    st.set_page_config(
        page_title="Zillow Property Search",
        page_icon="🏡",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    st.title("🏡 Real Estate Property Search")
    st.markdown("Enter a location (City, Zip Code, or Neighborhood) to find available property listings.")

    # Sidebar for Input
    with st.sidebar:
        st.header("Search Parameters")
        location = st.text_input(
            "Enter Location",
            "Chicago, IL",
            key="location_input"
        )
        search_button = st.button("Search Properties", type="primary", use_container_width=True)

        st.markdown("---")
        st.subheader("⚠️ API Setup Note")
        st.markdown(
            """
            This app uses the `zillow56` RapidAPI endpoint. To make this runnable, 
            you **must** replace `YOUR_RAPIDAPI_KEY` in the `app.py` file with your 
            actual key from RapidAPI.
            
            **For deployment**, save your key in Streamlit secrets 
            (`[secrets] rapidapi_key = "..."`) and read it using `st.secrets`.
            """
        )

    # Main Content Area Logic
    if search_button:
        if location:
            # Check for API key placeholder
            if RAPIDAPI_KEY == "YOUR_RAPIDAPI_KEY":
                st.error("The API Key placeholder is still present. Please replace 'YOUR_RAPIDAPI_KEY' in the Python file with your actual RapidAPI key.")
                return

            df_properties = search_properties(location)

            if not df_properties.empty:
                st.subheader(f"✅ Found {len(df_properties)} Listings for: {location}")

                # Configure the data editor for better display and interactivity
                st.data_editor(
                    df_properties,
                    column_config={
                        "Details Link": st.column_config.LinkColumn(
                            "Zillow Link",
                            help="Link to the full property details on Zillow",
                            display_text="View Details"
                        ),
                        "Price ($)": st.column_config.NumberColumn(
                            "Price ($)",
                            format="$%d",
                            help="Estimated or list price"
                        )
                    },
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info(f"Could not find any properties for '{location}' or an API error prevented results from being displayed.")
        else:
            st.warning("Please enter a location to begin your search.")

if __name__ == '__main__':
    main()
