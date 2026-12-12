terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
    local = {
      source  = "hashicorp/local"
      version = "~> 2.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# 1. Генерация SSH-ключа для доступа к EC2 и GitHub Actions
resource "tls_private_key" "ssh_key" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

resource "aws_key_pair" "generated_key" {
  key_name   = "ai-voice-chat-key"
  public_key = tls_private_key.ssh_key.public_key_openssh
}

resource "local_file" "private_key_pem" {
  content         = tls_private_key.ssh_key.private_key_pem
  filename        = "${path.module}/ai-voice-chat-key.pem"
  file_permission = "0400"
}

# 2. Создание S3 бакета для аудиофайлов
resource "aws_s3_bucket" "voice_storage" {
  bucket        = var.bucket_name
  force_destroy = true

  tags = {
    Name    = "AI Voice Chat Audio Storage"
    Project = "DevOps-Diploma"
  }
}

# 3. Настройка Security Group (порты 22 и 8000)
resource "aws_security_group" "chat_sg" {
  name        = "ai-voice-chat-sg"
  description = "Allow SSH and FastAPI traffic"

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Web Chat Port"
    from_port   = 8000
    to_port     = 8000
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }
}

# 4. Создание EC2 инстанса с автоустановкой Docker
resource "aws_instance" "chat_server" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  associate_public_ip_address = true
  key_name               = aws_key_pair.generated_key.key_name
  vpc_security_group_ids = [aws_security_group.chat_sg.id]
  security_groups        = [aws_security_group.chat_sg.name]

  user_data = <<-EOF
              #!/bin/bash
              apt-get update -y
              apt-get install -y docker.io docker-compose-v2 git
              systemctl start docker
              systemctl enable docker
              usermod -aG docker ubuntu
              EOF

  tags = {
    Name = "AI-Voice-Chat-Server"
  }
}
