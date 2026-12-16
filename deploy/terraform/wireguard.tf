# Site-to-site WireGuard gateway. Its private key is generated on first boot and its public key
# written to SSM; the office key comes in as a variable. Admin access: SSM Session Manager only.
data "aws_ssm_parameter" "al2023" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64"
}

resource "aws_security_group" "wg" {
  name        = "zt-wireguard"
  description = "WireGuard from the office firewall only; forwarded office traffic from the tunnel"
  vpc_id      = aws_vpc.main.id
  ingress {
    description = "WireGuard from the office public IP"
    from_port   = 51820
    to_port     = 51820
    protocol    = "udp"
    cidr_blocks = ["${var.office_public_ip}/32"]
  }
  ingress {
    description = "Replies from the private subnets to office hosts"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = aws_subnet.private[*].cidr_block
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_iam_role" "wg" {
  name = "zt-wireguard"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "ec2.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy_attachment" "wg_ssm" {
  role       = aws_iam_role.wg.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "wg_param" {
  role = aws_iam_role.wg.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = ["ssm:PutParameter", "ssm:GetParameter"], Resource = "arn:aws:ssm:${var.region}:*:parameter/zt/wireguard/*" }]
  })
}

resource "aws_iam_instance_profile" "wg" {
  name = "zt-wireguard"
  role = aws_iam_role.wg.name
}

resource "aws_instance" "wg" {
  ami                         = data.aws_ssm_parameter.al2023.value
  instance_type               = "t4g.small"
  subnet_id                   = aws_subnet.public.id
  vpc_security_group_ids      = [aws_security_group.wg.id]
  iam_instance_profile        = aws_iam_instance_profile.wg.name
  source_dest_check           = false # it routes office traffic
  associate_public_ip_address = true
  metadata_options {
    http_tokens = "required"
  }
  root_block_device {
    encrypted = true
  }
  user_data = templatefile("${path.module}/wg-user-data.sh.tftpl", {
    office_ip     = var.office_public_ip
    office_pubkey = var.office_wg_public_key
    office_cidr   = var.office_server_cidr
    region        = var.region
  })
}

resource "aws_eip" "wg" {
  instance = aws_instance.wg.id
  domain   = "vpc"
}

output "wireguard_endpoint" {
  value = "${aws_eip.wg.public_ip}:51820"
}
