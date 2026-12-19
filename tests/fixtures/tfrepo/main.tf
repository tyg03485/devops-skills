resource "x" "a" { cidr = "10.0.32.0/20" }
resource "x" "b" { cidr = "10.0.32.0/20" }  # duplicated on purpose
resource "x" "c" { cidr = "0.0.0.0/0" }
