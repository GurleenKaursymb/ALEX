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