# Idempotencia y métricas: una fila por mensaje de Meta. No guarda el texto del mensaje.
resource "aws_dynamodb_table" "consultas" {
  name         = "${local.name}-consultas"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "message_id"

  attribute {
    name = "message_id"
    type = "S"
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }
}

output "tabla_consultas" {
  value = aws_dynamodb_table.consultas.name
}
