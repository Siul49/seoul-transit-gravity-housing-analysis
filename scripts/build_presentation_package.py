import os
import shutil

def main():
    print("발표 패키지(Presentation Package) 구축 프로세스 시작...")
    
    # 1. 경로 설정
    source_script = "docs/06_최종_발표_스크립트_및_슬라이드_구성.md"
    source_images_dir = "docs/images"
    
    package_dir = "docs/presentation_package"
    package_images_dir = os.path.join(package_dir, "images")
    target_script = os.path.join(package_dir, "06_최종_발표_스크립트_및_슬라이드_구성.md")
    
    # 패키지 및 이미지 디렉토리 생성
    os.makedirs(package_images_dir, exist_ok=True)
    print(f"패키지 디렉토리 생성 완료: {package_images_dir}")
    
    # 2. 발표 스크립트 복사
    if os.path.exists(source_script):
        shutil.copy(source_script, target_script)
        print(f"발표 스크립트 복사 완료: {target_script}")
    else:
        print(f"Error: {source_script} 가 존재하지 않습니다.")
        return

    # 3. 7개 분류된 이미지 폴더 통째로 복사
    folders = [
        "1_skewness_distribution",
        "2_scatter_relationship",
        "3_vif_correlation",
        "4_ols_coefficients",
        "5_accessibility_ranking",
        "6_job_districts_value",
        "7_mdd_coefficients"
    ]
    
    for folder in folders:
        src_path = os.path.join(source_images_dir, folder)
        dest_path = os.path.join(package_images_dir, folder)
        
        # 만약 목적지 폴더가 이미 있으면 삭제 후 복사 (덮어쓰기 효과)
        if os.path.exists(dest_path):
            try:
                shutil.rmtree(dest_path)
                shutil.copytree(src_path, dest_path)
                print(f"시각화 폴더 갱신 완료: {src_path} -> {dest_path}")
            except Exception as e:
                print(f"Warning: rmtree 거부 ({e}). 개별 파일 덮어쓰기로 우회 진행합니다.")
                os.makedirs(dest_path, exist_ok=True)
                for file_name in os.listdir(src_path):
                    shutil.copy2(os.path.join(src_path, file_name), os.path.join(dest_path, file_name))
                print(f"시각화 폴더 내 개별 파일 덮어쓰기 완료: {src_path} -> {dest_path}")
        else:
            if os.path.exists(src_path):
                shutil.copytree(src_path, dest_path)
                print(f"시각화 폴더 신규 복사 완료: {src_path} -> {dest_path}")
            else:
                print(f"Warning: 원천 폴더 {src_path} 가 존재하지 않습니다. 스킵합니다.")
            
    # 4. 패키지 내 발표 스크립트의 이미지 경로를 상대 경로로 치환
    print("패키지 내 스크립트 이미지 참조 경로를 상대 경로로 치환 중...")
    with open(target_script, 'r', encoding='utf-8') as f:
        content = f.read()
        
    replacements = {
        "docs/images/6_job_districts_value/plot.png": "./images/6_job_districts_value/plot.png",
        "docs/images/5_accessibility_ranking/plot.png": "./images/5_accessibility_ranking/plot.png",
        "docs/images/2_scatter_relationship/plot.png": "./images/2_scatter_relationship/plot.png",
        "docs/images/3_vif_correlation/plot.png": "./images/3_vif_correlation/plot.png",
        "docs/images/4_ols_coefficients/plot.png": "./images/4_ols_coefficients/plot.png",
        "docs/images/7_mdd_coefficients/plot.png": "./images/7_mdd_coefficients/plot.png"
    }
    
    for old_p, new_p in replacements.items():
        content = content.replace(old_p, new_p)
        
    with open(target_script, 'w', encoding='utf-8') as f:
        f.write(content)
        
    print("발표자료 패키지 통합 및 상대경로 변환 프로세스가 성공적으로 완료되었습니다!")

if __name__ == '__main__':
    main()
