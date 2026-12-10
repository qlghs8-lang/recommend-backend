param([switch]$CheckOnly, [string]$EclipseLaunchPath)
$ErrorActionPreference='Stop'
# Inherit only known server settings. Never display/persist credentials or edit Eclipse launch/config files.
$names=@('AI_ENABLED','AI_MODEL','OPENAI_API_KEY','APP_TMDB_ENABLED','APP_TMDB_READACCESSTOKEN','APP_AI_WEBSEARCHENABLED','APP_AI_WEBSEARCHALLOWEDDOMAINS','JWT_SECRET')
function Get-BackendLaunchJwt {
    param([string]$ProjectRoot, [string]$LaunchPath)
    if($LaunchPath){$paths=@($LaunchPath)}else{
        $workspace=Split-Path -Parent $ProjectRoot
        if(-not (Test-Path -LiteralPath (Join-Path $workspace '.metadata'))){$workspace=Join-Path $env:USERPROFILE 'eclipse-workspace'}
        $launchRoot=Join-Path $workspace '.metadata/.plugins/org.eclipse.debug.core/.launches'
        $paths=@();if(Test-Path -LiteralPath $launchRoot){$paths=@(Get-ChildItem -LiteralPath $launchRoot -Filter '*.launch' -File | Select-Object -ExpandProperty FullName)}
    }
    $values=[System.Collections.Generic.List[string]]::new()
    foreach($path in $paths){
        $xml=$null;$reader=$null
        try{
            $settings=[System.Xml.XmlReaderSettings]::new();$settings.DtdProcessing=[System.Xml.DtdProcessing]::Prohibit;$settings.XmlResolver=$null;$settings.MaxCharactersInDocument=1048576
            $reader=[System.Xml.XmlReader]::Create($path,$settings);$xml=[System.Xml.XmlDocument]::new();$xml.XmlResolver=$null;$xml.Load($reader)
            $projects=@($xml.SelectNodes('/launchConfiguration/stringAttribute[@key="org.eclipse.jdt.launching.PROJECT_ATTR"]'))
            $mains=@($xml.SelectNodes('/launchConfiguration/stringAttribute[@key="org.eclipse.jdt.launching.MAIN_TYPE"]'))
            if($projects.Count -ne 1 -or $projects[0].GetAttribute('value') -ne 'recommend' -or $mains.Count -ne 1 -or $mains[0].GetAttribute('value') -ne 'com.example.recommend.RecommendApplication'){
                if($LaunchPath){throw 'The selected launch does not match the Recommend application.'};continue
            }
            $entries=@($xml.SelectNodes('/launchConfiguration/mapAttribute[@key="org.eclipse.debug.core.environmentVariables"]/mapEntry[@key="JWT_SECRET"]'))
            if($entries.Count -eq 1){$value=$entries[0].GetAttribute('value');if(-not [string]::IsNullOrWhiteSpace($value) -and -not $values.Contains($value)){$values.Add($value)}}
        }catch{if($LaunchPath){throw 'Cannot read a valid matching Eclipse launch setting. Values withheld.'}}
        finally{if($reader){$reader.Dispose()};$xml=$null;$value=$null}
    }
    if($values.Count -gt 1){throw 'Matching Eclipse launches have different JWT settings. Select the current application with -EclipseLaunchPath; values withheld.'}
    if($values.Count -eq 1){return $values[0]}
    return $null
}
$before=@{};$presentBefore=@{}
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    foreach($name in $names){
        $presentBefore[$name]=Test-Path -LiteralPath ('Env:'+$name)
        $before[$name]=[Environment]::GetEnvironmentVariable($name,'Process')
        $value=[Environment]::GetEnvironmentVariable($name,'User')
        if(-not [string]::IsNullOrWhiteSpace($value)){[Environment]::SetEnvironmentVariable($name,$value,'Process')}
    }
    Remove-Variable value -ErrorAction SilentlyContinue
    $jwtSource='environment'
    if([string]::IsNullOrWhiteSpace($env:JWT_SECRET)){
        $env:JWT_SECRET=Get-BackendLaunchJwt -ProjectRoot (Get-Location).Path -LaunchPath $EclipseLaunchPath
        $jwtSource='matching Eclipse launch'
    }
    $jwtConfigured=-not [string]::IsNullOrWhiteSpace($env:JWT_SECRET)
    $jwtValid=$jwtConfigured -and [Text.Encoding]::UTF8.GetByteCount($env:JWT_SECRET) -ge 32
    if($CheckOnly){
        Write-Output ('AI enabled={0}; model={1}; web={2}; TMDB={3}; provider credential configured={4}; TMDB credential configured={5}' -f $env:AI_ENABLED,$env:AI_MODEL,$env:APP_AI_WEBSEARCHENABLED,$env:APP_TMDB_ENABLED,(-not [string]::IsNullOrWhiteSpace($env:OPENAI_API_KEY)),(-not [string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)))
        Write-Output ('JWT configured={0}; valid length={1}; source={2}; value hidden' -f $jwtConfigured,$jwtValid,$jwtSource)
    }else{
        if(-not $jwtValid){throw 'JWT_SECRET is missing or shorter than 32 UTF-8 bytes. Reuse the existing application key through the process/user environment or a matching Eclipse launch; do not create a replacement key or paste it into chat.'}
        & .\mvnw.cmd spring-boot:run
        if($LASTEXITCODE -ne 0){throw 'Backend stopped; inspect the application log. Credentials withheld.'}
    }
}finally{
    foreach($name in $names){
        if($presentBefore[$name]){Set-Item -LiteralPath ('Env:'+$name) -Value $before[$name]}
        else{Remove-Item -LiteralPath ('Env:'+$name) -ErrorAction SilentlyContinue}
    }
    Pop-Location
}
