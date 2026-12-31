### My Fitbit Application Data Monitor

## Description
This application will be a locally hosted dashboard creator to aid in monitoring health data. Providing historical data as well as monthly, daily, and annual visualizations in a better format than fitnits native offerings

## Environment and Scheduled update
This will be hosted on a local server that has access to a PSQL database that exists locally. Currently it will make API calls to fitbit's appropriiate APIs at 1230AM PST

## Expected Flow:
1. Pull in data
2. Run cleaning functions to organize the data
3. Write to the PSQL table that is appropriate
4. Run PSQL Queries to extract data to power appropriate plotly visualizations for the application
5. Display these via Flask, that is hooked into JavaScript, CSS, HTML front end

## Development Checklist
### Auth and Token Management
1. Build authentication tooling for Fitbit APIs, PSQL Authentication
    1b. Implement token generation using `code` from query params - DONE
    1c. Store tokens securely for refresh_access_token() - DONE
    1d. Build PSQL connection class (psycopg2 or SQLAlchemy) - DONE
### Data Pipeline
2. Write wrapping functions to extract JSON data
    2b. What fitbit API endpoints do I need? - DONE
    2c. Write unit tests for functions - Will not complete
    2d. Design PSQL schema before writing dataframe to table functions (column types, primary keys, indexes on date columns) | Determine plotly visualizations - DONE
    2e. Build API retry handler + any custom Exceptions (FitbitRequest) - DONE
    2f. Build a logging output in case of overnight failures - DONE
    2g. Write queries to feed visualizations
### Frontend / Backend
3. Create a front end (JS, HTML, CSS), and a backend connecting them together (Flask) - DONE
    3b. Scope out specific Flask API endpoints that will be needed to streamline JS and CSS development - DONE
    3c. Add a Flask auth layer
### Hosting
4. Determine best way to host the locally run site so accessible via phone and home computer
    4b. Set up a static IP server to allow your phone access


## Miscellaneous technical challenges - Working portion of the document
1. How to pull the code created by the build authorization_url() function and pass it properly to exchange_code_for_token()? - DONE
2. How to write to local server PSQL tables? - DONE
3. How to setup a daily pull of the prior days data from the PSQL table? - DONE
4. How to integrate into Front end / back end?

## Miscellaneous design challenges
1. Where to store json of returned tokens?
2. How many pages or SPA for front end?
