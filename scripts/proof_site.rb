require "html-proofer"
require "nokogiri"
require "yaml"
require "uri"

# Base URLs are rewritten to the root of the local build. Network-dependent
# external resources are left to their providers; all internal links are checked.
HTMLProofer.check_directory("_site", {
  disable_external: true,
  enforce_https: false,
  ignore_empty_alt: true,
  ignore_missing_alt: false,
  swap_urls: { %r{^https://tonyjurg\.github\.io/Parashot/} => "/", %r{^/Parashot/} => "/" }
}).run

errors = []
Dir.glob("_site/**/*.html").each do |path|
  doc = Nokogiri::HTML(File.read(path, encoding: "UTF-8"))
  doc.css("table").each do |table|
    errors << "#{path}: empty table" unless table.css("td").any? { |cell| !cell.text.strip.empty? || cell.element_children.any? }
  end
end
portions = YAML.safe_load(File.read("_data/portion_facts.yml", encoding: "UTF-8"))
index = Nokogiri::HTML(File.read("_site/parashot.html", encoding: "UTF-8"))
errors << "Expected 54 index rows" unless index.css("#parasha-index tbody tr[data-book]").size == 54

portions.each do |portion|
  path = "_site#{portion.fetch("url")}index.html"
  doc = Nokogiri::HTML(File.read(path, encoding: "UTF-8"))
  errors << "#{path}: missing navigation" unless doc.css(".portion-nav").size == 2
  errors << "#{path}: missing charts" unless doc.css(".chart-grid img").size == 4
  errors << "#{path}: missing chart captions" unless doc.css(".stat-chart figcaption").size == 4 && doc.css(".stat-chart figcaption").all? { |caption| caption.text.include?("Torah") }
  errors << "#{path}: missing zoom links" unless doc.css(".stat-chart").size == 4 && doc.css(".stat-chart").all? { |figure| figure.at_css("a")["href"] == figure.at_css("img")["src"] }
  errors << "#{path}: missing key facts" unless doc.css(".key-facts dt").size == 9
  errors << "#{path}: missing distinctive findings" unless (3..5).cover?(doc.css(".distinctive-findings li").size)
  ["description", "og:description", "og:title", "og:image", "og:url"].each do |property|
    meta = doc.at_css("meta[property='#{property}'], meta[name='#{property}']")
    errors << "#{path}: missing #{property} metadata" unless meta && !meta["content"].to_s.strip.empty?
  end
  errors << "#{path}: missing top-term rows" unless doc.css("#top-terms-table tbody tr").size == 10
  reader = doc.at_css("#hebrew-reader")
  reader_path = "/Parashot/assets/data/hebrew/#{portion.fetch("number")}.json"
  unless reader && reader["data-source"] == reader_path && reader.css("input[data-annotation]").size == 4 &&
         File.file?("_site/assets/data/hebrew/#{portion.fetch("number")}.json")
    errors << "#{path}: missing Hebrew text or annotation options"
  end
  shebanq = doc.at_css(".shebanq-tool a")
  unless shebanq && shebanq["href"].start_with?("https://shebanq.ancient-data.org/hebrew/text?version=2021")
    errors << "#{path}: missing SHEBANQ reading link"
  end
  doc.css('a[href^="https://mybinder.org/v2/gh/tonyjurg/Parashot/"]').each do |anchor|
    uri = URI.parse(anchor["href"])
    file = URI.decode_www_form(uri.query.to_s).to_h["filepath"]
    unless uri.path.end_with?("/HEAD") && file && file.start_with?(portion.fetch("folder") + "/") && File.file?(file)
      errors << "#{path}: invalid Binder notebook target #{anchor["href"]}"
    end
  end
  %w[statistics terms hapax differences analysis-levenshtein_differences_MT_SP analysis-spelling_differences_SP_MT analysis-lexical_parallels].each do |section|
    heading = doc.at_css("h2##{section}")
    links = heading&.parent&.css(".analysis-source a")
    unless links && links.size == 2 && links[0].text == "Source" && links[1].text == "Reproduce"
      errors << "#{path}: missing contextual source or reproduction links for #{section}"
    end
  end

  ["index.html", "README.html"].each do |filename|
    redirect = "_site/#{portion.fetch("folder")}/#{filename}"
    markup = Nokogiri::HTML(File.read(redirect, encoding: "UTF-8"))
    refresh = markup.at_css('meta[http-equiv="refresh"]')
    unless refresh && refresh["content"].include?(portion.fetch("url"))
      errors << "#{redirect}: missing or incorrect redirect"
    end
  end
end
unless Dir.glob("_site/parashot/*/index.html").size == 54
  errors << "Expected 54 generated portion pages"
end
abort errors.join("\n") unless errors.empty?
