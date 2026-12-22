# Preflight the public source, including files Jekyll would silently skip.
require 'date'
require 'json'
require 'uri'
require 'yaml'

module NoteSource
  SLUG = /[a-z0-9]+(?:-[a-z0-9]+)*/
  FIGURE = /[A-Za-z0-9][A-Za-z0-9_-]*\.(?:png|jpe?g|webp|gif|svg)/
  FORMS = ['Research Note', 'Essay', 'Short Note'].freeze
  LANGUAGES = %w[en zh zh-Hans zh-Hant].freeze
  ARCHIVES = %w[research-notes essays short-notes].freeze
  FIELDS = %w[layout title date updated type lang translation_key tags description show_deck math toc paper_url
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
    reject.call('use Research Note, Essay or Short Note') unless FORMS.include?(fields.fetch('type', 'Research Note'))
    reject.call('expected en, zh, zh-Hans or zh-Hant') unless LANGUAGES.include?(fields.fetch('lang', 'en'))
    reject.call('reserved archive URL') if ARCHIVES.include?(slug)
    if fields.key?('translation_key')
      key = fields['translation_key']
      reject.call('use a stable hyphenated translation_key') unless key.is_a?(String) && key.match?(/\A#{SLUG}\z/)
    end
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
    reject.call('template text or empty body') if ['A specific research question', 'Untitled'].include?(fields['title']) ||
      body.gsub(/^#+ .*/, '').strip.empty? || body.include?('<!-- prompt:')
    reject.call('unresolved draft callout') if body.match?(/^>\s*\[!todo\]/i)
    reject.call('check for private comments or local references') if
      [body, *fields.values].join("\n").match?(%r{<!--|%%|obsidian://|file:///|/Users/|\.\./(?:Figures|Attachments|Drafts|Ready|Ideas|Published)/|!?\[\[[^\]\n]+\]\]}i)
    fields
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
    # Templates in a public Git tree may contain only an empty front matter shell.
    FORMS.each do |form|
      path = "_drafts/#{form.downcase.tr(' ', '-')}-template.md"
      next unless File.exist?(path)
      expected = %(---\nlayout: note\ntitle: ""\ntype: "#{form}"\nlang: en\npublished: false\n---)
      abort "#{path}: only blank templates belong in the public repository" unless
        !File.symlink?(path) && File.read(path).strip == expected
    end
    slugs = []
    manifest = []
    translations = {}
    Dir.glob('_posts/**/*', File::FNM_DOTMATCH).each do |path|
      next if %w[. .. .gitkeep .DS_Store].include?(File.basename(path))
      m = path.match(%r{\A_posts/(\d{4}-\d{2}-\d{2})-(#{SLUG})\.md\z})
      abort "#{path}: expected YYYY-MM-DD-slug.md" unless m && File.file?(path) && !File.symlink?(path)
      abort "#{path}: duplicate note slug" if slugs.include?(m[2])
      slugs << m[2]
      fields = check_post(path, m[1], m[2])
      lang = fields.fetch('lang', 'en')
      if (key = fields['translation_key'])
        translations[key] ||= []
        abort "#{path}: duplicate language for #{key}" if translations[key].include?(lang)
        translations[key] << lang
      end
      manifest << {slug: m[2], date: m[1], type: fields.fetch('type', 'Research Note'),
                   lang: lang, title: fields['title'], translation_key: fields['translation_key']}
    end
    Dir.glob('assets/notes/**/*', File::FNM_DOTMATCH).each do |path|
      next if %w[. .. .DS_Store].include?(File.basename(path))
      m = path.match(%r{\Aassets/notes/(#{SLUG})(?:/(#{FIGURE}))?\z})
      abort "#{path}: unexpected or orphan note asset" unless m && slugs.include?(m[1]) &&
        !File.symlink?(path) && (m[2] ? File.file?(path) : File.directory?(path))
      check_image(path, allow_svg: true) if m[2]
    end
    manifest
  end
end

if __FILE__ == $PROGRAM_NAME
  posts = NoteSource.check_tree
  puts JSON.generate(posts) if ARGV == ['--manifest']
end
