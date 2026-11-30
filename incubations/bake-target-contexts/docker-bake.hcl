variable "PLATFORM" {
  default = "linux/amd64"
}

group "default" {
  targets = ["consumer"]
}

target "base" {
  context    = "."
  dockerfile = "base.Dockerfile"
  platforms  = [PLATFORM]
}

target "consumer" {
  context    = "."
  dockerfile = "consumer.Dockerfile"
  platforms  = [PLATFORM]
  contexts = {
    base = "target:base"
  }
  output = ["type=local,dest=./out"]
}
