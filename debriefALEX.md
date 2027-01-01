ALEX - This is essentially a financial planner. It’s a commercial platform that will serve as a retirement and financial planning advisor powered by agentic AI. It can review an Equity Portfolio and assess it for factors like diversification. 

I cloned the ALEX  git repository to get started with the project. One of the folders already in there was Terraform, which has a number of subdirectories, each containing a different Terraform state, because my purpose is to deploy each one independently, not just one massive deployment which builds Alex in one script. 

I updated the Cursor Agent to start by reading the file gameplan.md inside the guides directory and inform itself of the whole infrastructure and code planning. 

In order to maintain my own version of the project, I created a separate repository on GitHub and connected my local project to it by changing the Git remote URL. I wanted my personal repository to contain the complete project code while maintaining a clean commit history of my own work. I therefore removed the existing local Git history and initialized a fresh Git repository without deleting any of the project files.

I have not yet, at this stage, configured GitHub Actions and automated deployment, but I will consider it when I reach the deployment stage of the project.   

→ The First phase was preparing the AWS environment and configuring the permissions required for the project. I set up a dedicated IAM group to manage the AWS services that ALEX would use. I created a custom IAM policy named AlexS3VectorAccess to provide access to Amazon S3 Vectors, a service used in the project for storing and searching vector embeddings. I then created an IAM group named AlexAccess and attached the following policies:   

* AmazonSageMakerFullAccess - This policy gives access to Amazon SageMaker, which ALEX uses to generate embeddings. Embeddings help convert text into numerical representations so that the system can work with and search information more effectively.
* AmazonBedrockFullAccess - This policy allows ALEX to use Amazon Bedrock, which provides the AI models needed to understand information and generate responses.
* CloudWatchEventsFullAccess - This policy provides access to EventBridge, which is used to schedule tasks and trigger workflows automatically. It helps ALEX run certain processes at scheduled times without needing someone to start them manually.
* AlexS3VectorsAccess - This is a custom policy created specifically for ALEX. It gives permission to use S3 Vectors, which stores vector data that can later be searched and retrieved by the application.

And I added my existing IAM user, aiengineer, to the group so that it can access these services. 

→ The second phase was deploying a SageMaker Serverless endpoint responsible for generating embeddings for ALEX's knowledge base. Embeddings are numerical representations of text. They allow the application to compare information based on its meaning rather than just matching exact words. This is useful when ALEX needs to retrieve relevant financial information to answer a user's questions.

* I used Amazon SageMaker because it’s a machine learning platform provided by AWS. It allows developers to deploy models, manage their infrastructure, monitor performance, and scale their applications. It also helps configure it with serverless deployment - The endpoint can automatically scale based on usage and scale down when it is idle, helping reduce costs.

The next part was configuring terraform and deploying the SageMaker infrastructure - Terraform created the infrastructure required to host the embedding model:

* IAM Role: Provides SageMaker with the permissions required to access AWS services and perform its tasks.
* SageMaker Model: Defines the model configuration and specifies the HuggingFace model to be used. The HuggingFace container configuration handles downloading the model.
* Serverless Endpoint: Provides an interface through which the application can send text and receive embedding results.

— After deployment, I used the Terraform outputs to identify the endpoint configuration and updated the project's .env file with the SageMaker endpoint name and further tested the SageMaker endpoint using the AWS CLI. The test involved sending a sample text payload to the endpoint and receiving the output in JSON format. The text "vectorize me" was processed by the embedding model and converted into a numerical vector containing 384 floating-point values. This demonstrated how text can be converted into embeddings that can later be stored and searched within ALEX's knowledge base.

— I used a serverless endpoint instead of an always-on SageMaker endpoint.

A serverless endpoint can scale down when it is not being used and automatically handle incoming requests when needed. This helps reduce the cost of keeping a model available for occasional requests.

During this guide, I also explored the concept of MLOps.

MLOps stands for Machine Learning Operations. It involves applying DevOps principles to machine learning systems so that models can be deployed, maintained, monitored, and updated reliably.

Some important MLOps concepts I learned about include:

* Model Versioning: Keeping track of different versions of a model as it evolves.
* Model Monitoring: Observing model performance and identifying potential problems.
* A/B Testing: Comparing different model versions to determine which performs better.
* Automated Retraining: Updating models when their performance decreases or when new data becomes available.
* Model Registry: Maintaining a central place to manage and track approved model versions.
* Pipeline Automation: Automating the steps involved in managing the machine learning workflow.

-I learned about model drift, which occurs when a model's performance becomes less reliable because the data or conditions it encounters in production change over time.

For example, in a financial application like ALEX, new financial terminology, changing user queries, and evolving market conditions may affect the relevance of information processed by the system.

SageMaker Model Monitor can help identify changes in data patterns and alert developers when the model's inputs or outputs differ significantly from expected baselines.



— SageMaker is useful when developers need to deploy a specific model, manage its infrastructure, customize its behavior, and monitor its performance.

Amazon Bedrock is useful when developers want to access managed foundation models through APIs without having to manage the model hosting infrastructure themselves.

→ In the third phase, I worked on building the document ingestion pipeline. This pipeline allows ALEX to take financial research documents, convert their text into numerical embeddings, and store them in a vector database so that the information can be retrieved later.

I created an S3 Vector bucket through the AWS Management Console. Unlike regular S3 buckets, S3 Vectors uses a separate namespace designed specifically for vector storage. After creating the bucket, I created a vector index named financial-research. I also added text under Non-filterable metadata before creating the index. This was important because S3 Vectors has a 2 KB limit for each piece of filterable metadata, while financial research documents can contain much longer text. Setting this key as non-filterable allows longer text to be stored without running into that filterable metadata size limitation. 

* The next step was preparing the lambda deployment package. The packaging process installed the required dependencies and created a lambda_function.zip file containing the Lambda function and its dependencies. This package was required because AWS Lambda needs the function code and its dependencies in a deployment-ready format. Terraform used this package while creating the Lambda infrastructure.
* I then initialized Terraform and applied the configuration to deploy the infrastructure. Terraform created the resources required for the ingestion pipeline, including the Lambda function and API Gateway endpoint. API Gateway provides an HTTP interface through which documents can be submitted to the Lambda function. API key authentication was configured to control access to this endpoint. The deployment completed successfully, and Terraform displayed the outputs required for the next configuration stage. 
* These included the S3 Vector bucket name, API endpoint URL, and API key ID. I used the AWS CLI to retrieve the API key value and planned to save these details in the project's .env file.
* The configuration allows the application to identify the correct vector bucket and communicate with the ingestion API securely using the API key.
* The ingestion pipeline connects multiple AWS services to process and store financial research.

→ In the fourth phase, I deployed the Researcher Agent for ALEX, an AI-powered service that generates financial research and automatically stores the generated information in the project's knowledge base. The Researcher accepts research requests, uses an AI model to generate investment insights, and sends the results to the ingestion pipeline for storage and later retrieval. The service is deployed as an AWS Lambda function packaged inside a Docker container.

The next step was configuring the infrastructure. I configured the required values in the project’s .env and terraform.tfvars files, including the AWS region for deploying the infrastructure, the OpenAI API key for OpenAI Agents SDK tracing, the ALEX API endpoint and API key, and the Bedrock region and researcher model.

I used Amazon Nova Pro through AWS Bedrock as the AI model. Bedrock handles model inference, while the OpenAI Agents SDK is used for agent orchestration and tracing.

This helped me understand that an application can use different services for different purposes instead of depending on a single AI provider for everything.

Next, I ran the deployment script. It created an Amazon ECR repository to store the Docker image and built the Researcher Docker image for the required linux/amd64 architecture. The image is then pushed to ECR, and Terraform is run to create the Lambda function, its IAM role, and its public Function URL. The Lambda function takes a bit to become active and then the service URL is displayed. 

The Researcher uses multiple AWS services and tools to complete its tasks:
- AWS Lambda: Runs the Researcher service without requiring a continuously running server.
- Amazon ECR: Stores the Docker image used by Lambda.
- Amazon Bedrock: Provides access to the Amazon Nova Pro model.
- OpenAI Agents SDK: Handles agent orchestration and tracing.
- Playwright MCP: Allows the agent to browse websites and retrieve information.
- API Gateway and the Ingestion Lambda: Receive and process the generated research.
- SageMaker: Generates embeddings for the research content.
- S3 Vectors: Stores the research in the project's knowledge base

* This gave me a very good understanding of how different cloud services can work together to build an agentic AI application.

The next part was basically testing the deployment. 

Before generating new research, I ran cleanup_s3vectors.py from backend/ingest to clear the existing test data.

The cleanup completed successfully and deleted four existing vectors.

I then ran uv run test_research.py from backend/researcher. 

-— My next step was to test the complete research pipeline. The Researcher Agent generates financial research using its AI model and browsing capabilities. The generated content is automatically sent to the ingestion pipeline. The ingestion Lambda processes the content, SageMaker generates its embeddings, and S3 Vectors stores the information along with relevant metadata. I then used the search script to verify that the generated research was available in the vector database. I also tested semantic search using different queries. This demonstrated that the system can retrieve related information based on meaning, even when the search query does not use exactly the same words as the stored research.

* This gave me a very good understanding of how vector databases support information retrieval in AI applications.

— I also explored an optional automated research feature using Amazon EventBridge and another Lambda function. When enabled, the scheduler triggers research every two hours. This allows the knowledge base to continuously collect financial information without requiring every research request to be started manually. I kept the scheduler disabled to avoid unnecessary background executions and potential AWS costs. 

→ The fifth phase was about building the database layer, which would allow the different services to store, retrieve, and manage information. The original project Repo used Amazon Aurora Serverless v2 with the AWS Data API. But since Aurora Serverless v2 requires a paid AWS account configuration that is unavailable under my AWS Free plan, I adapted the database layer to us Neon-PostgreSQL Free instead. 

My goal was to preserve the original application architecture and functionality while changing only the database infrastructure and its connection method. 

The reason why ALEX requires a database in the first place is that an AI application cannot rely on temporary memory alone. There needs to be a place to store information so that the data remains available even if the application stops or restarts. 

The original repo connects to Aurora through AWS data API which allows applications to execute SQL statements through AWS-managed API calls instead of maintaining a conventional database connection themselves. In simpler language, instead of connecting directly to the database, an application sends SQL commands to AWS, and AWS passes those commands to the Aurora database and returns the results. 

Instead of using Aurora, I created a database on Neon, which offers PostgreSQL databases on a Free plan. Instead of storing the database on my own computer, Neon stores it on its servers. This means ALEX can access the same database whenever it needs information. And my python application communicates with Neon using a PostgreSQL client. When ALEX needs information, the client sends a request to Neon. Neon processes the request and sends the result back. 

This was the most important code adaptation - replacing the original Aurora Data API client with a PostgreSQL client. The original application was designed around AWS Data API requests. Those requests use a different format from ordinary PostgreSQL database queries. Rather than rewriting every database model and application service, I created a compatibility layer in backend/database/src/client.py 

* The new client uses Psycopg 3, the PostgreSQL driver for Python. 
* The original application models were written to use the AWS Data API's parameter format. For example, the old client could receive parameters formatted with fields such as stringValue, longValue, doubleValue, booleanValue, and isNull. The new client converts those parameter formats into values that PostgreSQL can understand. It also converts named SQL parameters from the original format into Psycopg-compatible placeholders. This allowed me to preserve most of the original database models and their existing calling patterns. So the existing application components could continue to instantiate DataAPIClient without requiring a complete rewrite of every service.

There were two main reasons for choosing Neon:

* It could be hosted with a free plan. 
* Automatic Suspension: Neon can pause its compute resources when the database is not being used and then start them automatically when ALEX needs the database again. 

— After connecting ALEX to Neon, I ran 17 database migration steps which all completed successfully. A migration is a set of instructions which tell the database what to create or change. 

— I also created indexes which help the database to find information faster, Triggers which automatically perform certain actions when data changes, such as updating timestamps, and UUID extensions which allow the database to generate and work with unique IDs for records. 

* After creating the database tables, I needed to put some initial financial data into them. I did this using a script called seed_data.py - Seeding basically means adding initial data to a database so that the application has information to work with. The script helped me successfully add 22 financial instruments which gave ALEX some starting financial data to use when working with investment and portfolio information.

— ALEX uses a shared database package so that multiple backend services can access the same database functionality. This shared folder was located inside backend/database. The Database class was updated to initialize the PostgreSQL client and connect the models to it. So, I successfully rebuilt and synchronised the package. 

— Since I changed from Aurora to Neon, I needed to make sure that the exisiting ALEX code could work with the new database. Like mentioned, I kept the database models mostly unchanged and updated the database client underneath to use PostgreSQL. I also made one small change in backend/planner/market.py : Changed .execute() to .query() because the new PostgreSQL client uses .query() to retrieve records.

— The next step was performing multiple steps to ensure that the database layer was working:

* Connection Test: The connection test successfully connected to Neon PostgreSQL and confirmed that the database was accessible.
* Migration Test: The migration script successfully executed all 17 migrations, and there were zero migration errors. 
* Seed Test: The seed script successfully inserted 22 financial instruments.
* Database Verification: The verification script confirmed that all five expected tables existed.
* Model Layer Test: This tested the shared database models rather than only testing raw SQL connectivity. The model layer test completed successfully and closed its database connection.

— The next step was performing AWS Terraform Cleanup. Since the original Terraform configuration attempted to create Aurora infrastructure, it was necessary to clean up the AWS resources associated with the failed deployment.









