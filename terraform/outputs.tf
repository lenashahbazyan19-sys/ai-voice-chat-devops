output "ec2_public_ip" {
  description = "Публичный IP адрес сервера"
  value       = aws_instance.chat_server.public_ip
}

output "s3_bucket_name" {
  description = "Имя созданного S3 бакета"
  value       = aws_s3_bucket.voice_storage.id
}
