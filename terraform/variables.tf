variable "aws_region" {
  description = "Регион AWS"
  type        = string
  default     = "us-east-1"
}

variable "bucket_name" {
  description = "Уникальное имя для S3 бакета (должно быть уникальным во всем мире)"
  type        = string
  default     = "ai-voice-chat-lena-2026-storage"
}

variable "instance_type" {
  description = "Тип сервера EC2"
  type        = string
  default     = "t3.micro"
}
