variable "image" {
  description = "Container image of the url-shortener service pinned by full commit SHA"
  type        = string
  default     = "ghcr.io/abdirakhmantangirbergen/url-shortener:74c8e708e1cb5e0920fead1a692883f7874cdf3b"
}

variable "internal_port" {
  description = "The port my service listens on inside the container - the contract's PORT"
  type        = number
  default     = 8080
}

variable "host_port" {
  description = "The port on my laptop: http://localhost:<host_port>/healthz"
  type        = number
  default     = 8080
}

variable "restart_policy" {
  description = "What Docker does when my service exits: no, on-failure, always or unless-stopped"
  type        = string
  default     = "no"
}
