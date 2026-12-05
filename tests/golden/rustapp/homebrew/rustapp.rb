class Rustapp < Formula
  desc "Find duplicate files"
  homepage "https://example.org/rustapp"
  url "https://example.org/rustapp/archive/v0.3.0-rc1.tar.gz"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  license "MIT"

  depends_on "rust" => :build

  def install
    system "cargo", "install", *std_cargo_args
  end

  test do
    assert_predicate bin/"rustapp", :exist?
  end
end
