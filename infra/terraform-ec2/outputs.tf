output "ec2_host" {
  description = "Use as the GitHub secret EC2_HOST"
  value       = aws_eip.web.public_ip
}

output "ec2_username" {
  description = "Use as the GitHub secret EC2_USERNAME"
  value       = "ec2-user"
}

output "ssh_command" {
  value = "ssh -i <path-to-private-key> ec2-user@${aws_eip.web.public_ip}"
}

output "website_url" {
  value = "http://${aws_eip.web.public_ip}"
}
