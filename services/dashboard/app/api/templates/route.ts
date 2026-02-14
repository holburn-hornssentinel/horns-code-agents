import { NextRequest, NextResponse } from 'next/server';
import { readFileSync, readdirSync, writeFileSync, unlinkSync, existsSync } from 'fs';
import { join } from 'path';
import type { WorkflowTemplate, TemplateMetadata } from '@/types/template';

const TEMPLATES_DIR = join(process.cwd(), 'data', 'templates');

/**
 * GET /api/templates
 * Returns all templates (metadata only) or a specific template by ID
 */
export async function GET(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams;
    const id = searchParams.get('id');

    // If ID is provided, return full template
    if (id) {
      const templatePath = join(TEMPLATES_DIR, `${id}.json`);
      const templateData = readFileSync(templatePath, 'utf-8');
      const template: WorkflowTemplate = JSON.parse(templateData);

      return NextResponse.json(template);
    }

    // Otherwise, return all templates (metadata only)
    const files = readdirSync(TEMPLATES_DIR).filter((file) => file.endsWith('.json'));

    const templates: TemplateMetadata[] = files.map((file) => {
      const templatePath = join(TEMPLATES_DIR, file);
      const templateData = readFileSync(templatePath, 'utf-8');
      const template: WorkflowTemplate = JSON.parse(templateData);

      // Return metadata only (exclude nodes and edges)
      return {
        id: template.id,
        name: template.name,
        description: template.description,
        category: template.category,
        difficulty: template.difficulty,
        tags: template.tags,
        securityScore: template.securityScore,
        isBuiltIn: template.isBuiltIn,
        metadata: template.metadata,
      };
    });

    return NextResponse.json(templates);
  } catch (error) {
    console.error('Failed to load templates:', error);
    return NextResponse.json({ error: 'Failed to load templates' }, { status: 500 });
  }
}

/**
 * POST /api/templates
 * Save a new user template
 */
export async function POST(request: NextRequest) {
  try {
    const template: WorkflowTemplate = await request.json();

    // Validate required fields
    if (!template.name || !template.description || !template.category) {
      return NextResponse.json(
        { error: 'Missing required fields: name, description, category' },
        { status: 400 }
      );
    }

    // Generate ID from name (slugified)
    const id = template.id || template.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    const templatePath = join(TEMPLATES_DIR, `${id}.json`);

    // Check if template already exists
    if (existsSync(templatePath)) {
      return NextResponse.json(
        { error: 'Template with this ID already exists' },
        { status: 409 }
      );
    }

    // Mark as user template
    const userTemplate: WorkflowTemplate = {
      ...template,
      id,
      isBuiltIn: false,
    };

    // Write template to file
    writeFileSync(templatePath, JSON.stringify(userTemplate, null, 2), 'utf-8');

    return NextResponse.json(userTemplate, { status: 201 });
  } catch (error) {
    console.error('Failed to save template:', error);
    return NextResponse.json({ error: 'Failed to save template' }, { status: 500 });
  }
}

/**
 * DELETE /api/templates?id=xxx
 * Delete a user template (protects built-in templates)
 */
export async function DELETE(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams;
    const id = searchParams.get('id');

    if (!id) {
      return NextResponse.json({ error: 'Template ID is required' }, { status: 400 });
    }

    const templatePath = join(TEMPLATES_DIR, `${id}.json`);

    // Check if template exists
    if (!existsSync(templatePath)) {
      return NextResponse.json({ error: 'Template not found' }, { status: 404 });
    }

    // Read template to check if it's built-in
    const templateData = readFileSync(templatePath, 'utf-8');
    const template: WorkflowTemplate = JSON.parse(templateData);

    // Protect built-in templates
    if (template.isBuiltIn) {
      return NextResponse.json(
        { error: 'Cannot delete built-in templates' },
        { status: 403 }
      );
    }

    // Delete the template file
    unlinkSync(templatePath);

    return NextResponse.json({ success: true, id });
  } catch (error) {
    console.error('Failed to delete template:', error);
    return NextResponse.json({ error: 'Failed to delete template' }, { status: 500 });
  }
}
