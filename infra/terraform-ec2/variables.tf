variable "aws_region" {
  description = "AWS region (ap-south-1 = Mumbai)"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  type    = string
  default = "blog"
}

variable "instance_type" {
  description = "t3.small is comfortable for Flask + MySQL + Nginx. t3.micro works only with the swap file below."
  type        = string
  default     = "t3.small"
}

variable "my_ip_cidr" {
  description = "Your public IP as CIDR, e.g. 49.37.10.20/32. Only this IP can SSH in."
  type        = string
}

variable "public_key_path" {
  description = "Path to your SSH PUBLIC key (.pub). Use forward slashes on Windows."
  type        = string
}

variable "repo_url" {
  description = "HTTPS URL of the (public) GitHub repo to clone onto the server"
  type        = string
  default     = "https://github.com/Eswar-333/blog-devops-project.git"
}
