# MLflow Tracking Server Infrastructure

# S3 bucket for MLflow artifacts
resource "aws_s3_bucket" "mlflow_artifacts" {
  bucket = "${var.s3_bucket_name}-mlflow-artifacts"

  tags = {
    Name = "MLflow Artifacts Bucket"
  }
}

# Enable versioning for MLflow artifacts
resource "aws_s3_bucket_versioning" "mlflow_artifacts" {
  bucket = aws_s3_bucket.mlflow_artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

# VPC for MLflow server
resource "aws_vpc" "mlflow_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "MLflow VPC"
  }
}

# Public subnets for ALB
resource "aws_subnet" "mlflow_public_subnet_1" {
  vpc_id                  = aws_vpc.mlflow_vpc.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true

  tags = {
    Name = "MLflow Public Subnet 1"
  }
}

resource "aws_subnet" "mlflow_public_subnet_2" {
  vpc_id                  = aws_vpc.mlflow_vpc.id
  cidr_block              = "10.0.2.0/24"
  availability_zone       = data.aws_availability_zones.available.names[1]
  map_public_ip_on_launch = true

  tags = {
    Name = "MLflow Public Subnet 2"
  }
}

# Private subnets for ECS and RDS
resource "aws_subnet" "mlflow_private_subnet_1" {
  vpc_id            = aws_vpc.mlflow_vpc.id
  cidr_block        = "10.0.10.0/24"
  availability_zone = data.aws_availability_zones.available.names[0]

  tags = {
    Name = "MLflow Private Subnet 1"
  }
}

resource "aws_subnet" "mlflow_private_subnet_2" {
  vpc_id            = aws_vpc.mlflow_vpc.id
  cidr_block        = "10.0.11.0/24"
  availability_zone = data.aws_availability_zones.available.names[1]

  tags = {
    Name = "MLflow Private Subnet 2"
  }
}

# Internet Gateway
resource "aws_internet_gateway" "mlflow_igw" {
  vpc_id = aws_vpc.mlflow_vpc.id

  tags = {
    Name = "MLflow Internet Gateway"
  }
}

# NAT Gateway for private subnets
resource "aws_eip" "mlflow_nat_eip" {
  domain = "vpc"

  tags = {
    Name = "MLflow NAT Gateway EIP"
  }
}

resource "aws_nat_gateway" "mlflow_nat" {
  allocation_id = aws_eip.mlflow_nat_eip.id
  subnet_id     = aws_subnet.mlflow_public_subnet_1.id

  tags = {
    Name = "MLflow NAT Gateway"
  }

  depends_on = [aws_internet_gateway.mlflow_igw]
}

# Route table for public subnets
resource "aws_route_table" "mlflow_public_rt" {
  vpc_id = aws_vpc.mlflow_vpc.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.mlflow_igw.id
  }

  tags = {
    Name = "MLflow Public Route Table"
  }
}

# Route table for private subnets
resource "aws_route_table" "mlflow_private_rt" {
  vpc_id = aws_vpc.mlflow_vpc.id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.mlflow_nat.id
  }

  tags = {
    Name = "MLflow Private Route Table"
  }
}

# Route table associations
resource "aws_route_table_association" "mlflow_public_1" {
  subnet_id      = aws_subnet.mlflow_public_subnet_1.id
  route_table_id = aws_route_table.mlflow_public_rt.id
}

resource "aws_route_table_association" "mlflow_public_2" {
  subnet_id      = aws_subnet.mlflow_public_subnet_2.id
  route_table_id = aws_route_table.mlflow_public_rt.id
}

resource "aws_route_table_association" "mlflow_private_1" {
  subnet_id      = aws_subnet.mlflow_private_subnet_1.id
  route_table_id = aws_route_table.mlflow_private_rt.id
}

resource "aws_route_table_association" "mlflow_private_2" {
  subnet_id      = aws_subnet.mlflow_private_subnet_2.id
  route_table_id = aws_route_table.mlflow_private_rt.id
}

# Security group for ALB
resource "aws_security_group" "mlflow_alb_sg" {
  name        = "mlflow-alb-sg"
  description = "Security group for MLflow ALB"
  vpc_id      = aws_vpc.mlflow_vpc.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "MLflow ALB Security Group"
  }
}

# Security group for ECS tasks
resource "aws_security_group" "mlflow_ecs_sg" {
  name        = "mlflow-ecs-sg"
  description = "Security group for MLflow ECS tasks"
  vpc_id      = aws_vpc.mlflow_vpc.id

  ingress {
    from_port       = 5000
    to_port         = 5000
    protocol        = "tcp"
    security_groups = [aws_security_group.mlflow_alb_sg.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "MLflow ECS Security Group"
  }
}

# Security group for RDS
resource "aws_security_group" "mlflow_rds_sg" {
  name        = "mlflow-rds-sg"
  description = "Security group for MLflow RDS"
  vpc_id      = aws_vpc.mlflow_vpc.id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.mlflow_ecs_sg.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "MLflow RDS Security Group"
  }
}

# RDS subnet group
resource "aws_db_subnet_group" "mlflow_db_subnet_group" {
  name       = "mlflow-db-subnet-group"
  subnet_ids = [aws_subnet.mlflow_private_subnet_1.id, aws_subnet.mlflow_private_subnet_2.id]

  tags = {
    Name = "MLflow DB Subnet Group"
  }
}

# RDS PostgreSQL instance for MLflow backend store
resource "aws_db_instance" "mlflow_db" {
  identifier             = "mlflow-db"
  engine                 = "postgres"
  engine_version         = "15.4"
  instance_class         = var.mlflow_db_instance_class
  allocated_storage      = 20
  storage_type           = "gp3"
  db_name                = "mlflow"
  username               = var.mlflow_db_username
  password               = var.mlflow_db_password
  db_subnet_group_name   = aws_db_subnet_group.mlflow_db_subnet_group.name
  vpc_security_group_ids = [aws_security_group.mlflow_rds_sg.id]
  skip_final_snapshot    = true
  publicly_accessible    = false

  tags = {
    Name = "MLflow Database"
  }
}

# ECS Cluster
resource "aws_ecs_cluster" "mlflow_cluster" {
  name = "mlflow-cluster"

  tags = {
    Name = "MLflow ECS Cluster"
  }
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "mlflow_logs" {
  name              = "/ecs/mlflow"
  retention_in_days = 7

  tags = {
    Name = "MLflow Logs"
  }
}

# IAM role for ECS task execution
resource "aws_iam_role" "mlflow_ecs_execution_role" {
  name = "mlflow-ecs-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "MLflow ECS Execution Role"
  }
}

resource "aws_iam_role_policy_attachment" "mlflow_ecs_execution_role_policy" {
  role       = aws_iam_role.mlflow_ecs_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# IAM role for ECS task
resource "aws_iam_role" "mlflow_ecs_task_role" {
  name = "mlflow-ecs-task-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "MLflow ECS Task Role"
  }
}

# Policy for S3 access
resource "aws_iam_policy" "mlflow_s3_policy" {
  name        = "mlflow-s3-policy"
  description = "Policy for MLflow to access S3 artifacts bucket"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.mlflow_artifacts.arn,
          "${aws_s3_bucket.mlflow_artifacts.arn}/*"
        ]
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "mlflow_s3_policy_attachment" {
  role       = aws_iam_role.mlflow_ecs_task_role.name
  policy_arn = aws_iam_policy.mlflow_s3_policy.arn
}

# ECS Task Definition
resource "aws_ecs_task_definition" "mlflow_task" {
  family                   = "mlflow-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "512"
  memory                   = "1024"
  execution_role_arn       = aws_iam_role.mlflow_ecs_execution_role.arn
  task_role_arn            = aws_iam_role.mlflow_ecs_task_role.arn

  container_definitions = jsonencode([
    {
      name  = "mlflow"
      image = "ghcr.io/mlflow/mlflow:v2.9.2"
      portMappings = [
        {
          containerPort = 5000
          protocol      = "tcp"
        }
      ]
      environment = [
        {
          name  = "MLFLOW_BACKEND_STORE_URI"
          value = "postgresql://${var.mlflow_db_username}:${var.mlflow_db_password}@${aws_db_instance.mlflow_db.endpoint}/mlflow"
        },
        {
          name  = "MLFLOW_DEFAULT_ARTIFACT_ROOT"
          value = "s3://${aws_s3_bucket.mlflow_artifacts.bucket}/mlflow-artifacts"
        }
      ]
      command = [
        "mlflow",
        "server",
        "--host",
        "0.0.0.0",
        "--port",
        "5000",
        "--backend-store-uri",
        "postgresql://${var.mlflow_db_username}:${var.mlflow_db_password}@${aws_db_instance.mlflow_db.endpoint}/mlflow",
        "--default-artifact-root",
        "s3://${aws_s3_bucket.mlflow_artifacts.bucket}/mlflow-artifacts"
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.mlflow_logs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "mlflow"
        }
      }
    }
  ])

  tags = {
    Name = "MLflow Task Definition"
  }
}

# Application Load Balancer
resource "aws_lb" "mlflow_alb" {
  name               = "mlflow-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.mlflow_alb_sg.id]
  subnets            = [aws_subnet.mlflow_public_subnet_1.id, aws_subnet.mlflow_public_subnet_2.id]

  tags = {
    Name = "MLflow ALB"
  }
}

# Target Group
resource "aws_lb_target_group" "mlflow_tg" {
  name        = "mlflow-tg"
  port        = 5000
  protocol    = "HTTP"
  vpc_id      = aws_vpc.mlflow_vpc.id
  target_type = "ip"

  health_check {
    enabled             = true
    healthy_threshold   = 2
    interval            = 30
    matcher             = "200"
    path                = "/health"
    port                = "traffic-port"
    protocol            = "HTTP"
    timeout             = 5
    unhealthy_threshold = 2
  }

  tags = {
    Name = "MLflow Target Group"
  }
}

# ALB Listener
resource "aws_lb_listener" "mlflow_listener" {
  load_balancer_arn = aws_lb.mlflow_alb.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.mlflow_tg.arn
  }
}

# ECS Service
resource "aws_ecs_service" "mlflow_service" {
  name            = "mlflow-service"
  cluster         = aws_ecs_cluster.mlflow_cluster.id
  task_definition = aws_ecs_task_definition.mlflow_task.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = [aws_subnet.mlflow_private_subnet_1.id, aws_subnet.mlflow_private_subnet_2.id]
    security_groups  = [aws_security_group.mlflow_ecs_sg.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.mlflow_tg.arn
    container_name   = "mlflow"
    container_port   = 5000
  }

  depends_on = [aws_lb_listener.mlflow_listener]

  tags = {
    Name = "MLflow ECS Service"
  }
}

# Data source for availability zones
data "aws_availability_zones" "available" {
  state = "available"
}
