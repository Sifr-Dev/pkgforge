class Pyapp < Formula
  desc "Count words in text files"
  homepage "https://example.org/pyapp"
  url "https://example.org/pyapp/releases/pyapp-2.1.0.tar.gz"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  license "MIT"

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_predicate bin/"pyapp", :exist?
  end
end
