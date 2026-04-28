locals {
  tags = {
    Project     = var.project
    Environment = var.env
  }
}

resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = merge(local.tags, { Name = "${var.project}-vpc-${var.env}" })
}

resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = ["10.0.1.0/24", "10.0.2.0/24"][count.index]
  availability_zone = ["us-east-1a", "us-east-1b"][count.index]

  tags = merge(local.tags, { Name = "${var.project}-private-${count.index + 1}-${var.env}" })
}

resource "aws_subnet" "public" {
  count                   = 2
  vpc_id                  = aws_vpc.main.id
  cidr_block              = ["10.0.101.0/24", "10.0.102.0/24"][count.index]
  availability_zone       = ["us-east-1a", "us-east-1b"][count.index]
  map_public_ip_on_launch = true

  tags = merge(local.tags, { Name = "${var.project}-public-${count.index + 1}-${var.env}" })
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = merge(local.tags, { Name = "${var.project}-igw-${var.env}" })
}

resource "aws_eip" "nat" {
  domain = "vpc"

  tags       = merge(local.tags, { Name = "${var.project}-nat-eip-${var.env}" })
  depends_on = [aws_internet_gateway.main]
}

resource "aws_nat_gateway" "main" {
  allocation_id = aws_eip.nat.id
  subnet_id     = aws_subnet.public[0].id

  tags       = merge(local.tags, { Name = "${var.project}-nat-${var.env}" })
  depends_on = [aws_internet_gateway.main]
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = merge(local.tags, { Name = "${var.project}-public-rt-${var.env}" })
}

resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.main.id
  }

  tags = merge(local.tags, { Name = "${var.project}-private-rt-${var.env}" })
}

resource "aws_route_table_association" "private" {
  count          = 2
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}

# Outbound-only SG attached to every Lambda function
resource "aws_security_group" "lambda_sg" {
  name        = "${var.project}-lambda-sg-${var.env}"
  description = "Lambda functions: unrestricted egress, no ingress"
  vpc_id      = aws_vpc.main.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
    description = "Allow all outbound"
  }

  tags = merge(local.tags, { Name = "${var.project}-lambda-sg-${var.env}" })
}

# DB SG – only accepts connections from the Lambda SG
resource "aws_security_group" "db_sg" {
  name        = "${var.project}-db-sg-${var.env}"
  description = "Aurora PostgreSQL: allow port 5432 from Lambda SG only"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.lambda_sg.id]
    description     = "PostgreSQL from Lambda"
  }

  tags = merge(local.tags, { Name = "${var.project}-db-sg-${var.env}" })
}
