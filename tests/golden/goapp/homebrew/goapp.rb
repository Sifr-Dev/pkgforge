class Goapp < Formula
  desc "Tail log files over HTTP"
  homepage "https://example.org/goapp"
  url "https://example.org/goapp/archive/v1.4.2.tar.gz"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  license "MIT"

  depends_on "go" => :build

  def install
    system "go", "build", *std_go_args(ldflags: "-s -w")
  end

  test do
    assert_predicate bin/"goapp", :exist?
  end
end
