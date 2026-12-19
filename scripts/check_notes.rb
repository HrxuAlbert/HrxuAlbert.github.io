# Preflight the public source, including files Jekyll would silently skip.
require 'date'
require 'uri'
require 'yaml'

module NoteSource
  SLUG = /[a-z0-9]+(?:-[a-z0-9]+)*/
  FIGURE = /[A-Za-z0-9][A-Za-z0-9_-]*\.(?:png|jpe?g|webp|gif|svg)/
  FIELDS = %w[layout title date updated type tags description show_deck math toc paper_url
              code_url data_url image image_alt published].freeze

  def self.read(path)
    text = File.read(path, encoding: 'UTF-8').gsub("\r\n", "\n")
    match = text.match(/\A---\n(.*?)\n---(?:\n|\z)(.*)\z/m)
    abort "#{path}: missing YAML front matter" unless match
    yaml, body = match.captures
    fields = YAML.safe_load(yaml, permitted_classes: [Date])
    abort "#{path}: expected a YAML mapping" unless fields.is_a?(Hash)
    keys = YAML.parse(yaml).root.children.each_slice(2).map { |key, _| key.value }
    abort "#{path}: duplicate metadata key" unless keys.uniq == keys
    [fields, body]
  rescue Psych::Exception, ArgumentError
    abort "#{path}: invalid YAML or date"
  end

  def self.check_post(path, date, slug)
    fields, body = read(path)
    reject = ->(reason) { abort "#{path}: #{reason}" }
    reject.call('unexpected metadata, keep private fields outside the repo') unless (fields.keys - FIELDS).empty?
    reject.call('expected note layout') unless fields.fetch('layout', 'note') == 'note'
    reject.call('unpublished post in public source') unless fields.fetch('published', true) == true
    reject.call('date must match the filename') unless fields.fetch('date', date).to_s == date
    reject.call('future post') if Date.iso8601(date) > Date.today
    if fields['updated']
      value = fields['updated'].to_s
      reject.call('updated must be between publication and today') unless
        value.match?(/\A\d{4}-\d{2}-\d{2}\z/) && Date.iso8601(value).between?(Date.iso8601(date), Date.today)
    end
    %w[math toc show_deck].each do |flag|
      reject.call("#{flag} must be a boolean") unless [true, false].include?(fields.fetch(flag, false))
    end
    %w[title description type image_alt].each do |field|
      next unless field == 'title' || fields.key?(field)
      value = fields[field]
      reject.call("check #{field}") unless value.is_a?(String) && !value.strip.empty? && !value.include?('{{')
    end
    tags = fields.fetch('tags', [])
    reject.call('expected a list of tags') unless tags.is_a?(Array) && tags.all? { |t| t.is_a?(String) && !t.strip.empty? }
    %w[paper_url code_url data_url].each do |field|
      next unless fields.key?(field)
      link = URI.parse(fields[field].to_s)
      reject.call("use a public HTTPS link for #{field}") unless link.is_a?(URI::HTTPS) && link.host && !link.userinfo
    end
    if fields.key?('image') || fields.key?('image_alt')
      reject.call('provide image_alt and a share image belonging to this note') unless
        fields['image_alt'] && fields['image'].to_s.match?(%r{\A/assets/notes/#{slug}/#{FIGURE}\z})
    end
    reject.call('template text or empty body') if fields['title'] == 'A specific research question' ||
      body.gsub(/^#+ .*/, '').strip.empty? || body.include?('<!-- prompt:')
    reject.call('unresolved draft callout') if body.match?(/^>\s*\[!todo\]/i)
    reject.call('check for private comments or local references') if
      body.match?(%r{<!--|%%|obsidian://|file:///|/Users/|\.\./(?:Figures|Attachments|Drafts|Ready)/|!\[\[}i)
  rescue ArgumentError, URI::InvalidURIError
    abort "#{path}: invalid date or resource URL"
  end

  def self.check_image(path, allow_svg: false)
    head = File.binread(path, 512)
    valid = case File.extname(path)
            when '.png' then head.start_with?("\x89PNG\r\n\x1a\n".b)
            when '.jpg', '.jpeg' then head.start_with?("\xff\xd8\xff".b)
            when '.webp' then head.start_with?('RIFF') && head[8, 4] == 'WEBP'
            when '.gif' then head.start_with?('GIF87a', 'GIF89a')
            when '.svg' then allow_svg && head.match?(/<svg\b/i)
            end
    abort "#{path}: check image format" unless valid
  end

  def self.check_tree
    ENV['TZ'] = 'Europe/London'
    slugs = []
    Dir.glob('_posts/**/*', File::FNM_DOTMATCH).each do |path|
      next if %w[. .. .gitkeep .DS_Store].include?(File.basename(path))
      m = path.match(%r{\A_posts/(\d{4}-\d{2}-\d{2})-(#{SLUG})\.md\z})
      abort "#{path}: expected YYYY-MM-DD-slug.md" unless m && File.file?(path) && !File.symlink?(path)
      abort "#{path}: duplicate note slug" if slugs.include?(m[2])
      slugs << m[2]
      check_post(path, m[1], m[2])
    end
    Dir.glob('assets/notes/**/*', File::FNM_DOTMATCH).each do |path|
      next if %w[. .. .DS_Store].include?(File.basename(path))
      m = path.match(%r{\Aassets/notes/(#{SLUG})(?:/(#{FIGURE}))?\z})
      abort "#{path}: unexpected or orphan note asset" unless m && slugs.include?(m[1]) &&
        !File.symlink?(path) && (m[2] ? File.file?(path) : File.directory?(path))
      check_image(path, allow_svg: true) if m[2]
    end
  end
end

NoteSource.check_tree if __FILE__ == $PROGRAM_NAME
