// Shadow.Generator — public feature class wrapping the bundled shadow-cli executable.
// Host code uses cs.Shadow.Generator; internal code uses cs.Generator.
//
//   var $tool : cs.Shadow.Generator
//   $tool:=cs.Shadow.Generator.new("macOS-universal")
//   $result:=$tool.generate($inputFile; $outputFile; New object("type"; "drop"; "blur"; 10))
//
// All methods are synchronous (30s process timeout) and return
// {ok:True; stdout; stderr; exitCode; value} on success or
// {ok:False; error:{code; message}} on failure. CLI errors are decoded from the
// versioned JSON envelope (protocol 1) on stdout/stderr; see Documentation/Classes/Generator.md.

property _cli : cs._CLI

Class constructor($target : Text)
	This._cli:=cs._CLI.new("shadow-cli"; $target)

Function version()->$result : Object
	$result:=This._decode(This._cli.execute(New collection("--version")); "version")

Function capabilities()->$result : Object
	$result:=This._decode(This._cli.execute(New collection("capabilities")); "capabilities")

// generate <input> <output> — composite the shadow with the original image.
// $input: 4D.File, Text platform path, 4D.Picture or Blob.
// $output: 4D.File or Text platform path.
// $options: Object with shadow parameters (see class documentation).
Function generate($input : Variant; $output : Variant; $options : Variant)->$result : Object
	$result:=This._run("generate"; $input; $output; $options)

// shadow-only <input> <output> — output only the shadow layer.
Function shadowOnly($input : Variant; $output : Variant; $options : Variant)->$result : Object
	$result:=This._run("shadow-only"; $input; $output; $options)

// Picture-in / picture-out: input is normalized to a temporary file, the CLI
// writes PNG to a second temporary file, and the result is returned as a
// 4D.Picture. Both temporary files are always deleted.
Function generatePicture($input : Variant; $options : Variant)->$result : Object
	$result:=This._pictureRun("generate"; $input; $options)

Function shadowOnlyPicture($input : Variant; $options : Variant)->$result : Object
	$result:=This._pictureRun("shadow-only"; $input; $options)

Function _run($command : Text; $input : Variant; $output : Variant; $options : Variant)->$result : Object
	var $inFile; $outFile : Object
	$inFile:=This._inputFile($input)
	If (Not($inFile.ok))
		return $inFile
	End if
	$outFile:=This._outputFile($output)
	If (Not($outFile.ok))
		If ($inFile.temporary)
			$inFile.file.delete()
		End if
		return $outFile
	End if
	$result:=This._execute($command; $inFile.file; $outFile.file; $options; False)
	If ($inFile.temporary)
		$inFile.file.delete()
	End if

Function _execute($command : Text; $inputFile : 4D.File; $outputFile : 4D.File; $options : Variant; $pngOnly : Boolean)->$result : Object
	var $built : Object
	$built:=This._arguments($command; $inputFile; $outputFile; $options; $pngOnly)
	If (Not($built.ok))
		return $built
	End if
	$result:=This._decode(This._cli.execute($built.arguments); $command)

Function _pictureRun($command : Text; $input : Variant; $options : Variant)->$result : Object
	var $inFile : Object
	var $outFile : 4D.File
	var $pic : Picture
	var $previous : Text
	var CLI_LastErrors : Collection
	$inFile:=This._inputFile($input)
	If (Not($inFile.ok))
		return $inFile
	End if
	$outFile:=Get 4D folder(Temporary folder).file("shadow-out-"+Generate UUID+".png")
	$result:=This._execute($command; $inFile.file; $outFile; $options; True)
	If ($inFile.temporary)
		$inFile.file.delete()
	End if
	If (Not($result.ok))
		If ($outFile.exists)
			$outFile.delete()
		End if
		return $result
	End if
	$previous:=Method called on error(ek local)
	CLI_LastErrors:=Null
	ON ERR CALL("_CaptureError"; ek local)
	$pic:=$outFile.picture
	ON ERR CALL($previous; ek local)
	If ($outFile.exists)
		$outFile.delete()
	End if
	If (($pic=Null) | (Value type($pic)#Is picture) | (CLI_LastErrors#Null))
		CLI_LastErrors:=Null
		$result.ok:=False
		$result.error:=New object("code"; "invalid_protocol"; "message"; "CLI output is not a decodable picture")
		return $result
	End if
	CLI_LastErrors:=Null
	$result.value:=New object("picture"; $pic; "width"; $result.value.width; "height"; $result.value.height; "format"; "png")

Function _tempFile($prefix : Text; $ext : Text)->$file : 4D.File
	$file:=Get 4D folder(Temporary folder).file($prefix+Generate UUID+$ext)

Function _inputFile($input : Variant)->$resolved : Object
	var $file : 4D.File
	var $previous : Text
	var CLI_LastErrors : Collection
	$resolved:=New object("ok"; False; "temporary"; False)
	Case of
		: (Value type($input)=Is object)
			If (Not(OB Instance of($input; 4D.File)))
				$resolved.error:=New object("code"; "invalid_argument"; "message"; "Input must be a 4D.File, Text path, 4D.Picture or Blob")
				return $resolved
			End if
			$resolved.ok:=True
			$resolved.file:=$input
		: (Value type($input)=Is text)
			$resolved.ok:=True
			$resolved.file:=File($input; fk platform path)
		: (Value type($input)=Is picture)
			$file:=This._tempFile("shadow-in-"; ".png")
			$previous:=Method called on error(ek local)
			CLI_LastErrors:=Null
			ON ERR CALL("_CaptureError"; ek local)
			$file.picture:=$input
			ON ERR CALL($previous; ek local)
			If (CLI_LastErrors#Null)
				CLI_LastErrors:=Null
				If ($file.exists)
					$file.delete()
				End if
				$resolved.error:=New object("code"; "invalid_argument"; "message"; "Could not encode input Picture as PNG")
				return $resolved
			End if
			CLI_LastErrors:=Null
			$resolved.ok:=True
			$resolved.file:=$file
			$resolved.temporary:=True
		: (Value type($input)=Is blob)
			$file:=This._tempFile("shadow-in-"; ".png")
			$previous:=Method called on error(ek local)
			CLI_LastErrors:=Null
			ON ERR CALL("_CaptureError"; ek local)
			BLOB TO DOCUMENT($input; $file.path)
			ON ERR CALL($previous; ek local)
			If (CLI_LastErrors#Null)
				CLI_LastErrors:=Null
				If ($file.exists)
					$file.delete()
				End if
				$resolved.error:=New object("code"; "invalid_argument"; "message"; "Could not write input Blob to a temporary file")
				return $resolved
			End if
			CLI_LastErrors:=Null
			$resolved.ok:=True
			$resolved.file:=$file
			$resolved.temporary:=True
		Else
			$resolved.error:=New object("code"; "invalid_argument"; "message"; "Input must be a 4D.File, Text path, 4D.Picture or Blob")
	End case

Function _outputFile($output : Variant)->$resolved : Object
	$resolved:=New object("ok"; False)
	Case of
		: (Value type($output)=Is object)
			If (Not(OB Instance of($output; 4D.File)))
				$resolved.error:=New object("code"; "invalid_argument"; "message"; "Output must be a 4D.File or Text path")
				return $resolved
			End if
			$resolved.ok:=True
			$resolved.file:=$output
		: (Value type($output)=Is text)
			$resolved.ok:=True
			$resolved.file:=File($output; fk platform path)
		Else
			$resolved.error:=New object("code"; "invalid_argument"; "message"; "Output must be a 4D.File or Text path")
	End case

Function _arguments($command : Text; $inputFile : 4D.File; $outputFile : 4D.File; $options : Variant; $pngOnly : Boolean)->$built : Object
	var $args : Collection
	var $allowed; $numbers; $texts : Collection
	var $key; $value : Variant
	var $text : Text
	$allowed:=New collection("type"; "opacity"; "offset-x"; "offset-y"; "blur"; "color"; "scale"; "angle"; "length"; "fade"; "edge"; "curve-depth"; "light-x"; "light-y"; "light-z"; "canvas-expand"; "format"; "background")
	$numbers:=New collection("opacity"; "offset-x"; "offset-y"; "blur"; "scale"; "angle"; "curve-depth"; "light-x"; "light-y"; "light-z"; "canvas-expand")
	$texts:=New collection("type"; "color"; "fade"; "edge"; "format"; "background")
	$args:=New collection($command; "--input"; $inputFile; "--output"; $outputFile)
	If (($options=Null) | (Value type($options)=Is undefined))
		If ($pngOnly)
			$args.push("--format"; "png")
		End if
		$built:=New object("ok"; True; "arguments"; $args)
		return $built
	End if
	If (Value type($options)#Is object)
		$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; "Options must be an Object"))
		return $built
	End if
	For each ($key; OB Keys($options))
		If ($allowed.indexOf($key)<0)
			$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; "Unsupported option: "+$key))
			return $built
		End if
		$value:=$options[$key]
		If ($value#Null)
			Case of
				: ($numbers.indexOf($key)>=0)
					Case of
						: ((Value type($value)=Is real) | (Value type($value)=Is longint) | (Value type($value)=Is integer))
							$text:=JSON Stringify($value)
						: (Value type($value)=Is text)
							If (Not(Match regex("^-?[0-9]+([.][0-9]+)?([eE][+-]?[0-9]+)?$"; $value)))
								$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; $key+" must be a Number or decimal Text"))
								return $built
							End if
							$text:=$value
						Else
							$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; $key+" must be a Number or decimal Text"))
							return $built
					End case
					$args.push("--"+$key; $text)
				: ($key="length")
					Case of
						: (Value type($value)=Is text)
							$text:=$value
						: ((Value type($value)=Is real) | (Value type($value)=Is longint) | (Value type($value)=Is integer))
							$text:=JSON Stringify($value)
						Else
							$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; "length must be Text or a Number"))
							return $built
					End case
					If (Position(Char(0); $text; *)>0)
						$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; "NUL is not permitted in options"))
						return $built
					End if
					$args.push("--"+$key; $text)
				: ($texts.indexOf($key)>=0)
					If (Value type($value)#Is text)
						$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; $key+" must be Text"))
						return $built
					End if
					If (Position(Char(0); $value; *)>0)
						$built:=New object("ok"; False; "error"; New object("code"; "invalid_argument"; "message"; "NUL is not permitted in options"))
						return $built
					End if
					$args.push("--"+$key; $value)
			End case
		End if
	End for each
	If ($pngOnly)
		$args.push("--format"; "png")
	End if
	$built:=New object("ok"; True; "arguments"; $args)

Function _jsonObject($text : Text)->$parsed : Object
	var $payload : Variant
	var $previous : Text
	var CLI_LastErrors : Collection
	$previous:=Method called on error(ek local)
	CLI_LastErrors:=Null
	ON ERR CALL("_CaptureError"; ek local)
	$payload:=JSON Parse($text)
	ON ERR CALL($previous; ek local)
	If (CLI_LastErrors#Null)
		CLI_LastErrors:=Null
		$parsed:=New object("ok"; False)
		return $parsed
	End if
	CLI_LastErrors:=Null
	If (Value type($payload)#Is object)
		$parsed:=New object("ok"; False)
		return $parsed
	End if
	$parsed:=New object("ok"; True; "value"; $payload)

Function _validEnvelope($payload : Variant; $command : Text; $isError : Boolean)->$valid : Boolean
	$valid:=False
	If (Value type($payload)#Is object)
		return $valid
	End if
	If ((Value type($payload.protocol)#Is real) & (Value type($payload.protocol)#Is longint) & (Value type($payload.protocol)#Is integer))
		return $valid
	End if
	If ($payload.protocol#1)
		return $valid
	End if
	If ($isError)
		If (Value type($payload.error)#Is object)
			return $valid
		End if
		If ((Value type($payload.error.code)#Is text) | (Value type($payload.error.message)#Is text))
			return $valid
		End if
		$valid:=True
		return $valid
	End if
	If (OB Is defined($payload; "error"))
		return $valid
	End if
	Case of
		: ($command="version")
			If (Value type($payload.version)#Is text)
				return $valid
			End if
		: ($command="capabilities")
			If (Value type($payload.capabilities)#Is object)
				return $valid
			End if
		: (($command="generate") | ($command="shadow-only"))
			If ($payload.ok#True)
				return $valid
			End if
			If (Value type($payload.output)#Is text)
				return $valid
			End if
			If (((Value type($payload.width)=Is real) | (Value type($payload.width)=Is longint) | (Value type($payload.width)=Is integer)) & ($payload.width>0))
				return $valid
			End if
			If (((Value type($payload.height)=Is real) | (Value type($payload.height)=Is longint) | (Value type($payload.height)=Is integer)) & ($payload.height>0))
				return $valid
			End if
		Else
			return $valid
	End case
	$valid:=True

Function _decode($result : Object; $command : Text)->$decoded : Object
	var $payload : Variant
	var $parsed : Object
	var $stream : Text
	If (Not($result.ok))
		// Launch/process failures that are not a CLI envelope pass through.
		If ((Value type($result.error)=Is object) & ($result.error.code#"cli_error"))
			return $result
		End if
		// Nonzero exit: the CLI reports errors as a JSON envelope on stderr.
		$stream:=$result.stderr
		If ((Value type($stream)#Is text) | ($stream=""))
			return $result
		End if
		If (Not(Match regex("^[^\r\n]+\n$"; $stream)))
			$result.error:=New object("code"; "invalid_protocol"; "message"; "CLI error response must be one JSON line ending in LF")
			return $result
		End if
		$parsed:=This._jsonObject($stream)
		If (Not($parsed.ok))
			$result.error:=New object("code"; "invalid_protocol"; "message"; "CLI stderr is not a JSON object"; "details"; $stream)
			return $result
		End if
		$payload:=$parsed.value
		If (Not(This._validEnvelope($payload; $command; True)))
			$result.error:=New object("code"; "invalid_protocol"; "message"; "Invalid CLI error envelope")
			return $result
		End if
		$result.ok:=False
		$result.error:=$payload.error
		$result.value:=$payload
		return $result
	End if
	// Success: one JSON line on stdout, empty stderr, exit code zero.
	If ((Value type($result.stdout)#Is text) | ($result.stderr#"") | ($result.exitCode#0))
		$result.ok:=False
		$result.error:=New object("code"; "invalid_protocol"; "message"; "Success requires Text stdout, empty Text stderr and exit code zero")
		return $result
	End if
	If (Not(Match regex("^[^\r\n]+\n$"; $result.stdout)))
		$result.ok:=False
		$result.error:=New object("code"; "invalid_protocol"; "message"; "CLI response must be one JSON line ending in LF")
		return $result
	End if
	$parsed:=This._jsonObject($result.stdout)
	If (Not($parsed.ok))
		$result.ok:=False
		$result.error:=New object("code"; "invalid_protocol"; "message"; "CLI response is not a JSON object"; "details"; $result.stdout)
		return $result
	End if
	$payload:=$parsed.value
	If (Not(This._validEnvelope($payload; $command; False)))
		$result.ok:=False
		$result.error:=New object("code"; "invalid_protocol"; "message"; "Invalid CLI response envelope")
		return $result
	End if
	$result.value:=$payload
	$decoded:=$result
