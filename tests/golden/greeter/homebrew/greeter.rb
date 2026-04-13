class Greeter < Formula
  desc "Print a greeting in English or Arabic"
  homepage "https://example.org/greeter"
  url "greeter-1.0.0.tar.gz"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  license "MIT"

  def install
    system "make", "install", "PREFIX=#{prefix}"
  end

  test do
    assert_predicate bin/"greet", :exist?
  end
end
