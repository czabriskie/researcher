env         = "dev"
project     = "researcher"
region      = "us-east-1"
aws_profile = "personal"

cognito_callback_urls = ["http://localhost:5173/callback"]
cognito_logout_urls   = ["http://localhost:5173"]

# db_master_password is intentionally omitted here.
# Supply it at plan/apply time:
#   export TF_VAR_db_master_password="your-secure-password"
