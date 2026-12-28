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







